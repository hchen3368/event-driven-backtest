# Building an Event-Driven Backtest from Scratch

**Purpose**: A complete guide for engineers to implement an event-driven backtest system using functional programming principles.

**Audience**: Engineers building a new backtest system or understanding the architecture deeply.

---

## Table of Contents

1. [Design Principles](#1-design-principles)
2. [Core Data Structures](#2-core-data-structures)
3. [Event System](#3-event-system)
4. [Handler Pattern](#4-handler-pattern)
5. [Data Registry](#5-data-registry)
6. [Handler Implementations](#6-handler-implementations)
7. [The Backtest Loop](#7-the-backtest-loop)
8. [Putting It All Together](#8-putting-it-all-together)
9. [Testing Strategy](#9-testing-strategy)
10. [Extension Points](#10-extension-points)

---

## 1. Design Principles

### 1.1 Functional Programming Core

The system is built on FP principles:

```python
# Pure functions: same input → same output, no side effects
def handler(event: Event, context: Context) -> tuple[Context, list[Event]]:
    ...

# Immutable data: never mutate, always return new
@dataclass(frozen=True)
class Context:
    positions: Positions

    def with_positions(self, new_positions: Positions) -> "Context":
        return replace(self, positions=new_positions)
```

**Why FP?**
- **Testability**: Pure functions are trivial to test
- **Debugging**: No hidden state mutations to track
- **Parallelization**: Immutable data is thread-safe
- **Reasoning**: Function behavior is predictable

### 1.2 Key Principles

| Principle | Description |
|-----------|-------------|
| **Immutability** | All data structures are frozen; updates return new instances |
| **Pure Handlers** | Handlers are `(event, context) → (context, events)` with no side effects |
| **Explicit State** | All state lives in Context; no global variables |
| **Composition** | Complex behavior built from simple, composable handlers |
| **Data as Configuration** | Behavior controlled by data, not code branching |

---

## 2. Core Data Structures

### 2.1 Context: The Single Source of Truth

Context carries ALL state through the system. It's immutable - handlers return new contexts.

```python
from dataclasses import dataclass, replace
from datetime import date
from typing import Any

@dataclass(frozen=True)
class Positions:
    """Portfolio positions with quantities and values."""
    data: pl.DataFrame  # [trading_item_id, quantity, price, market_value]

    def total_value(self) -> float:
        return self.data["market_value"].sum()

    def to_weights(self) -> pl.DataFrame:
        total = self.total_value()
        return self.data.with_columns(
            (pl.col("market_value") / total).alias("weight")
        ).select(["trading_item_id", "weight"])


@dataclass(frozen=True)
class IterationState:
    """State for the current trading day."""
    as_of_date: date
    selection: pl.DataFrame | None = None      # Selected securities
    desired_weights: pl.DataFrame | None = None  # Target portfolio weights
    trades_executed: pl.DataFrame | None = None  # Trades made today


@dataclass(frozen=True)
class PersistentState:
    """State that persists across days."""
    positions: Positions
    previous_positions: Positions | None = None  # For return calculation
    daily_values: list[tuple[date, float]] = ()  # Historical portfolio values

    def append_value(self, dt: date, value: float) -> "PersistentState":
        return replace(self, daily_values=(*self.daily_values, (dt, value)))


@dataclass(frozen=True)
class Context:
    """Complete backtest state - immutable, passed through all handlers."""
    config: BacktestConfig
    registry: DataRegistry
    iteration: IterationState
    persistent: PersistentState

    # Fluent update methods - always return new Context
    def with_iteration(self, **updates) -> "Context":
        return replace(self, iteration=replace(self.iteration, **updates))

    def with_persistent(self, **updates) -> "Context":
        return replace(self, persistent=replace(self.persistent, **updates))

    def with_selection(self, selection: pl.DataFrame) -> "Context":
        return self.with_iteration(selection=selection)

    def with_weights(self, weights: pl.DataFrame) -> "Context":
        return self.with_iteration(desired_weights=weights)

    def with_positions(self, positions: Positions) -> "Context":
        return self.with_persistent(positions=positions)
```

### 2.2 Configuration as Data

Configuration drives behavior without code changes:

```python
@dataclass(frozen=True)
class SelectionConfig:
    method: str           # "top_fractile", "threshold", etc.
    column: str           # Feature column to select on
    value: float          # Threshold or fractile value
    ascending: bool = False


@dataclass(frozen=True)
class SizingConfig:
    method: str           # "equal_weight", "risk_parity", etc.
    params: dict = field(default_factory=dict)


@dataclass(frozen=True)
class BacktestConfig:
    selection: SelectionConfig
    sizing: SizingConfig
    initial_capital: float = 1_000_000.0
    predict_frequency: str = "monthly"  # When to generate signals
    trade_frequency: str = "monthly"    # When to execute trades
```

---

## 3. Event System

### 3.1 Event Base Class

Events are immutable, comparable (for priority queue), and carry minimal data:

```python
from dataclasses import dataclass
from datetime import date
from enum import IntEnum


class EventPriority(IntEnum):
    """Lower number = processed earlier in the day."""
    CORPORATE_ACTION = 10
    DIVIDEND_EX_DATE = 20
    CLIENT_FLOW = 30
    MARKET_DATA = 40
    SIGNAL_GENERATION = 60
    PORTFOLIO_CONSTRUCTION = 80
    TRADE_EXECUTION = 90
    END_OF_DAY = 100


@dataclass(frozen=True, order=True)
class Event:
    """Base event class. Ordered by (timestamp, priority) for queue."""
    timestamp: date
    priority: EventPriority = field(compare=True)

    def __lt__(self, other: "Event") -> bool:
        # Enable heapq ordering: (date, priority)
        return (self.timestamp, self.priority) < (other.timestamp, other.priority)
```

### 3.2 Concrete Event Types

Each event type has a specific purpose and default priority:

```python
@dataclass(frozen=True)
class MarketDataEvent(Event):
    """Start of day - prices available, begin processing."""
    priority: EventPriority = field(default=EventPriority.MARKET_DATA, compare=True)


@dataclass(frozen=True)
class SignalGenerationEvent(Event):
    """Time to generate trading signals (model prediction, selection)."""
    priority: EventPriority = field(default=EventPriority.SIGNAL_GENERATION, compare=True)


@dataclass(frozen=True)
class PortfolioConstructionEvent(Event):
    """Time to construct target portfolio (sizing)."""
    priority: EventPriority = field(default=EventPriority.PORTFOLIO_CONSTRUCTION, compare=True)


@dataclass(frozen=True)
class TradeExecutionEvent(Event):
    """Time to execute trades to reach target portfolio."""
    priority: EventPriority = field(default=EventPriority.TRADE_EXECUTION, compare=True)


@dataclass(frozen=True)
class EndOfDayEvent(Event):
    """End of day - finalization, return calculation."""
    priority: EventPriority = field(default=EventPriority.END_OF_DAY, compare=True)


# Future event types (Phase 2+)
@dataclass(frozen=True)
class DividendEvent(Event):
    """Dividend payment or ex-date."""
    trading_item_id: int
    amount: float
    priority: EventPriority = field(default=EventPriority.DIVIDEND_EX_DATE, compare=True)


@dataclass(frozen=True)
class ClientFlowEvent(Event):
    """Cash contribution or withdrawal."""
    amount: float  # Positive = contribution, negative = withdrawal
    priority: EventPriority = field(default=EventPriority.CLIENT_FLOW, compare=True)
```

### 3.3 DAG Constraint

**Critical Rule**: A handler at priority P can only emit events with priority > P for the same day.

This prevents infinite loops and guarantees termination:

```python
def validate_event_emission(source: Event, emitted: list[Event]) -> None:
    """Raise if any emitted event violates DAG constraint."""
    for event in emitted:
        if event.timestamp == source.timestamp:
            if event.priority <= source.priority:
                raise ValueError(
                    f"DAG violation: {type(source).__name__} (priority {source.priority}) "
                    f"cannot emit {type(event).__name__} (priority {event.priority}) "
                    f"on same day. Emitted events must have higher priority."
                )
```

---

## 4. Handler Pattern

### 4.1 Handler Type Signature

A handler is a pure function with this signature:

```python
from typing import Callable

# The core type: pure function from (event, context) to (context, events)
HandlerFn = Callable[[Event, Context], tuple[Context, list[Event]]]
```

### 4.2 Handler Specification

Handlers declare what they consume and produce for validation:

```python
@dataclass(frozen=True)
class HandlerSpec:
    """Metadata about a handler for dispatch and validation."""
    name: str
    consumes: type[Event]              # Event type this handler processes
    produces: tuple[type[Event], ...]  # Event types this handler may emit
    handler: HandlerFn                  # The actual handler function
```

### 4.3 Handler Factory Pattern

Handlers are created by factory functions that close over dependencies:

```python
def make_signal_handler(config: SelectionConfig) -> HandlerSpec:
    """Factory: creates a signal handler with config baked in."""

    def handle(event: SignalGenerationEvent, context: Context) -> tuple[Context, list[Event]]:
        # Handler logic here - config is captured in closure
        ...

    return HandlerSpec(
        name="signal",
        consumes=SignalGenerationEvent,
        produces=(PortfolioConstructionEvent, EndOfDayEvent),
        handler=handle,
    )
```

### 4.4 Dispatch Function

The dispatcher routes events to handlers:

```python
def create_dispatch(handlers: list[HandlerSpec]) -> Callable[[Event, Context], tuple[Context, list[Event]]]:
    """Create a dispatch function from handler specs.

    Validates DAG constraints at creation time.
    Returns a pure function for event routing.
    """
    # Build lookup: event_type → list of handlers
    handler_map: dict[type[Event], list[HandlerFn]] = defaultdict(list)
    for spec in handlers:
        handler_map[spec.consumes].append(spec.handler)

    # Validate DAG at build time
    _validate_dag(handlers)

    def dispatch(event: Event, context: Context) -> tuple[Context, list[Event]]:
        """Route event to handlers, collect emitted events."""
        all_emitted: list[Event] = []

        for handler in handler_map.get(type(event), []):
            context, emitted = handler(event, context)
            validate_event_emission(event, emitted)  # Runtime DAG check
            all_emitted.extend(emitted)

        return context, all_emitted

    return dispatch


def _validate_dag(handlers: list[HandlerSpec]) -> None:
    """Validate that handler produces respect DAG constraint."""
    for spec in handlers:
        consumes_priority = spec.consumes.__dataclass_fields__["priority"].default
        for produces_type in spec.produces:
            # EndOfDayEvent is always valid (terminal)
            if produces_type == EndOfDayEvent:
                continue
            produces_priority = produces_type.__dataclass_fields__["priority"].default
            if produces_priority <= consumes_priority:
                raise ValueError(
                    f"Handler '{spec.name}' violates DAG: "
                    f"consumes {spec.consumes.__name__} (priority {consumes_priority}) "
                    f"but produces {produces_type.__name__} (priority {produces_priority})"
                )
```

---

## 5. Data Registry

### 5.1 Purpose

The Data Registry provides lazy, cached access to datasets. Handlers request data by name; the registry handles loading, caching, and filtering.

### 5.2 Dataset Definition

```python
from typing import Callable
import polars as pl

@dataclass
class DatasetDefinition:
    """How to load and process a dataset."""
    name: str
    loader: Callable[[], pl.LazyFrame]  # Function to load data
    date_column: str = "pricing_date"   # Column for date filtering
    cache_policy: str = "full"          # "full", "window", "none"


@dataclass
class DataRegistry:
    """Lazy, cached access to datasets."""

    _definitions: dict[str, DatasetDefinition]
    _cache: dict[str, pl.DataFrame] = field(default_factory=dict)
    _base_path: Path = None

    def register(self, definition: DatasetDefinition) -> None:
        """Register a dataset definition."""
        self._definitions[definition.name] = definition

    def get(
        self,
        name: str,
        start_date: date | None = None,
        end_date: date | None = None,
        trading_item_ids: list[int] | None = None,
    ) -> pl.DataFrame:
        """Get dataset, optionally filtered by date range and securities."""

        # Load and cache if needed
        if name not in self._cache:
            defn = self._definitions[name]
            self._cache[name] = defn.loader().collect()

        df = self._cache[name]

        # Apply filters
        if start_date is not None:
            date_col = self._definitions[name].date_column
            df = df.filter(pl.col(date_col) >= start_date)
        if end_date is not None:
            date_col = self._definitions[name].date_column
            df = df.filter(pl.col(date_col) <= end_date)
        if trading_item_ids is not None:
            df = df.filter(pl.col("trading_item_id").is_in(trading_item_ids))

        return df

    # Convenience methods for common datasets
    def get_prices(self, as_of_date: date, trading_item_ids: list[int] | None = None) -> pl.DataFrame:
        return self.get("prices", start_date=as_of_date, end_date=as_of_date, trading_item_ids=trading_item_ids)

    def get_features(self, as_of_date: date) -> pl.DataFrame:
        return self.get("features", end_date=as_of_date)

    def get_universe(self, as_of_date: date) -> pl.DataFrame:
        return self.get("universes", start_date=as_of_date, end_date=as_of_date)
```

### 5.3 Registry Setup

```python
def create_registry(config: DataConfig) -> DataRegistry:
    """Create and configure a data registry."""
    registry = DataRegistry()

    # Register core datasets
    registry.register(DatasetDefinition(
        name="prices",
        loader=lambda: pl.scan_parquet(config.prices_path),
        date_column="pricing_date",
    ))

    registry.register(DatasetDefinition(
        name="features",
        loader=lambda: pl.scan_parquet(config.features_path),
        date_column="pricing_date",
    ))

    registry.register(DatasetDefinition(
        name="universes",
        loader=lambda: pl.scan_parquet(config.universes_path),
        date_column="as_of_date",
    ))

    registry.register(DatasetDefinition(
        name="returns",
        loader=lambda: pl.scan_parquet(config.returns_path),
        date_column="pricing_date",
    ))

    return registry
```

---

## 6. Handler Implementations

Each handler contains its full logic - no wrapping of "steps".

### 6.1 MarketDataHandler

Processes start-of-day: mark-to-market, save previous positions, check policies.

```python
def make_market_data_handler(
    predict_policy: Callable[[date], bool],
) -> HandlerSpec:
    """Create handler for market data processing.

    Responsibilities:
    1. Save previous_positions (for return calculation)
    2. Mark positions to market with current prices
    3. Handle corporate actions (delistings)
    4. Decide: emit SignalGenerationEvent or TradeExecutionEvent

    Args:
        predict_policy: Function that returns True if signals should be generated today
    """

    def handle(event: MarketDataEvent, context: Context) -> tuple[Context, list[Event]]:
        as_of_date = event.timestamp
        positions = context.persistent.positions

        # 1. Save previous positions (before any updates)
        context = context.with_persistent(previous_positions=positions)

        # 2. Mark to market
        prices = context.registry.get_prices(as_of_date)
        updated_positions = _mark_to_market(positions, prices, as_of_date)

        # 3. Handle corporate actions (delistings = securities with no price)
        updated_positions, delisting_cash = _handle_delistings(updated_positions, prices)
        if delisting_cash > 0:
            updated_positions = _add_cash(updated_positions, delisting_cash)

        context = context.with_positions(updated_positions)

        # 4. Decide next event based on policy
        if predict_policy(as_of_date):
            return context, [SignalGenerationEvent(timestamp=as_of_date)]
        else:
            # No prediction today - skip to execution (which will do nothing)
            return context, [TradeExecutionEvent(timestamp=as_of_date)]

    return HandlerSpec(
        name="market_data",
        consumes=MarketDataEvent,
        produces=(SignalGenerationEvent, TradeExecutionEvent),
        handler=handle,
    )


def _mark_to_market(positions: Positions, prices: pl.DataFrame, as_of_date: date) -> Positions:
    """Update position values with current prices."""
    updated = positions.data.join(
        prices.select(["trading_item_id", "price_close"]),
        on="trading_item_id",
        how="left",
    ).with_columns([
        pl.col("price_close").alias("price"),
        (pl.col("quantity") * pl.col("price_close")).alias("market_value"),
    ]).drop("price_close")

    return Positions(data=updated)


def _handle_delistings(positions: Positions, prices: pl.DataFrame) -> tuple[Positions, float]:
    """Remove delisted securities (no price), return cash value."""
    # Securities with no price are considered delisted
    with_prices = positions.data.join(
        prices.select(["trading_item_id", "price_close"]),
        on="trading_item_id",
        how="left",
    )

    delisted = with_prices.filter(pl.col("price_close").is_null())
    delisting_cash = delisted["market_value"].sum() if len(delisted) > 0 else 0.0

    remaining = with_prices.filter(pl.col("price_close").is_not_null()).drop("price_close")

    return Positions(data=remaining), delisting_cash
```

### 6.2 SignalHandler

Generates trading signals: feature retrieval, optional model prediction, security selection.

```python
def make_signal_handler(
    config: SelectionConfig,
    model: Model | None = None,
) -> HandlerSpec:
    """Create handler for signal generation.

    Responsibilities:
    1. Get features for current universe
    2. Apply model prediction (optional)
    3. Select securities based on config
    4. Decide: emit PortfolioConstructionEvent or EndOfDayEvent

    Args:
        config: Selection configuration (method, column, threshold)
        model: Optional trained model for prediction
    """

    def handle(event: SignalGenerationEvent, context: Context) -> tuple[Context, list[Event]]:
        as_of_date = event.timestamp

        # 1. Get universe and features
        universe = context.registry.get_universe(as_of_date)
        universe_ids = universe["trading_item_id"].to_list()

        features = context.registry.get_features(as_of_date)
        features = features.filter(pl.col("trading_item_id").is_in(universe_ids))

        # 2. Apply model prediction (optional)
        if model is not None:
            predictions = model.predict(features)
            features = features.with_columns(predictions.alias("prediction"))

        # 3. Select securities
        selected = _apply_selection(features, config)

        # 4. Dynamic decision based on selection result
        if selected is None or len(selected) == 0:
            # No selection → skip sizing/execution
            return context, [EndOfDayEvent(timestamp=as_of_date)]

        context = context.with_selection(selected)
        return context, [PortfolioConstructionEvent(timestamp=as_of_date)]

    return HandlerSpec(
        name="signal",
        consumes=SignalGenerationEvent,
        produces=(PortfolioConstructionEvent, EndOfDayEvent),
        handler=handle,
    )


def _apply_selection(features: pl.DataFrame, config: SelectionConfig) -> pl.DataFrame:
    """Apply selection method to features."""
    if config.method == "top_fractile":
        n = int(len(features) * config.value)
        return features.sort(config.column, descending=not config.ascending).head(n)

    elif config.method == "threshold":
        if config.ascending:
            return features.filter(pl.col(config.column) <= config.value)
        else:
            return features.filter(pl.col(config.column) >= config.value)

    else:
        raise ValueError(f"Unknown selection method: {config.method}")
```

### 6.3 PortfolioHandler

Constructs target portfolio: applies sizing model to selected securities.

```python
def make_portfolio_handler(config: SizingConfig) -> HandlerSpec:
    """Create handler for portfolio construction.

    Responsibilities:
    1. Get selected securities from context
    2. Apply sizing model to compute target weights
    3. Decide: emit TradeExecutionEvent or EndOfDayEvent

    Args:
        config: Sizing configuration (method, params)
    """

    def handle(event: PortfolioConstructionEvent, context: Context) -> tuple[Context, list[Event]]:
        as_of_date = event.timestamp
        selected = context.iteration.selection

        # Safety check (shouldn't happen if signal handler worked correctly)
        if selected is None or len(selected) == 0:
            return context, [EndOfDayEvent(timestamp=as_of_date)]

        # Get current weights for sizing models that need them
        current_weights = context.persistent.positions.to_weights()

        # Apply sizing model
        target_weights = _apply_sizing(
            selected=selected,
            current_weights=current_weights,
            config=config,
            registry=context.registry,
            as_of_date=as_of_date,
        )

        # Dynamic decision based on sizing result
        if target_weights is None or len(target_weights) == 0:
            return context, [EndOfDayEvent(timestamp=as_of_date)]

        context = context.with_weights(target_weights)
        return context, [TradeExecutionEvent(timestamp=as_of_date)]

    return HandlerSpec(
        name="portfolio",
        consumes=PortfolioConstructionEvent,
        produces=(TradeExecutionEvent, EndOfDayEvent),
        handler=handle,
    )


def _apply_sizing(
    selected: pl.DataFrame,
    current_weights: pl.DataFrame,
    config: SizingConfig,
    registry: DataRegistry,
    as_of_date: date,
) -> pl.DataFrame:
    """Apply sizing model to compute target weights."""
    trading_item_ids = selected["trading_item_id"].to_list()
    n = len(trading_item_ids)

    if config.method == "equal_weight":
        return pl.DataFrame({
            "trading_item_id": trading_item_ids,
            "weight": [1.0 / n] * n,
        })

    elif config.method == "risk_parity":
        # Get historical returns for volatility calculation
        returns = registry.get(
            "returns",
            end_date=as_of_date,
            trading_item_ids=trading_item_ids,
        )

        # Calculate volatilities
        volatilities = _calculate_volatilities(returns, config.params)

        # Inverse volatility weighting
        inv_vol = 1.0 / volatilities
        weights = inv_vol / inv_vol.sum()

        return pl.DataFrame({
            "trading_item_id": trading_item_ids,
            "weight": weights,
        })

    else:
        raise ValueError(f"Unknown sizing method: {config.method}")


def _calculate_volatilities(returns: pl.DataFrame, params: dict) -> np.ndarray:
    """Calculate rolling volatilities for each security."""
    window = params.get("window", 252)
    min_periods = params.get("min_periods", 126)

    vols = []
    for tid in returns["trading_item_id"].unique():
        sec_returns = returns.filter(pl.col("trading_item_id") == tid)["return_1d"]
        if len(sec_returns) >= min_periods:
            vol = sec_returns.tail(window).std() * np.sqrt(252)
        else:
            vol = np.nan
        vols.append(vol)

    return np.array(vols)
```

### 6.4 ExecutionHandler

Executes trades to reach target portfolio.

```python
def make_execution_handler() -> HandlerSpec:
    """Create handler for trade execution.

    Responsibilities:
    1. Get target weights from context
    2. Convert weights to target positions
    3. Calculate trades needed
    4. Execute trades (update positions)
    5. Always emit EndOfDayEvent
    """

    def handle(event: TradeExecutionEvent, context: Context) -> tuple[Context, list[Event]]:
        as_of_date = event.timestamp
        target_weights = context.iteration.desired_weights

        # If no target weights, nothing to do
        if target_weights is None:
            return context, [EndOfDayEvent(timestamp=as_of_date)]

        # Get current state
        positions = context.persistent.positions
        total_value = positions.total_value()
        prices = context.registry.get_prices(as_of_date)

        # Convert weights to target positions
        target_positions = _weights_to_positions(
            weights=target_weights,
            total_value=total_value,
            prices=prices,
            as_of_date=as_of_date,
        )

        # Calculate and record trades
        trades = _calculate_trades(positions, target_positions)
        context = context.with_iteration(trades_executed=trades)

        # Update positions
        context = context.with_positions(target_positions)

        return context, [EndOfDayEvent(timestamp=as_of_date)]

    return HandlerSpec(
        name="execution",
        consumes=TradeExecutionEvent,
        produces=(EndOfDayEvent,),
        handler=handle,
    )


def _weights_to_positions(
    weights: pl.DataFrame,
    total_value: float,
    prices: pl.DataFrame,
    as_of_date: date,
) -> Positions:
    """Convert target weights to positions."""
    # Join weights with prices
    positions = weights.join(
        prices.select(["trading_item_id", "price_close"]),
        on="trading_item_id",
        how="inner",  # Only securities with prices
    )

    # Calculate quantities
    positions = positions.with_columns([
        (pl.col("weight") * total_value).alias("target_value"),
        pl.col("price_close").alias("price"),
    ]).with_columns([
        (pl.col("target_value") / pl.col("price")).floor().alias("quantity"),
    ]).with_columns([
        (pl.col("quantity") * pl.col("price")).alias("market_value"),
    ])

    # Add cash for remainder
    invested = positions["market_value"].sum()
    cash = total_value - invested

    cash_row = pl.DataFrame({
        "trading_item_id": [1],  # Cash ID
        "weight": [cash / total_value],
        "price": [1.0],
        "quantity": [cash],
        "market_value": [cash],
    })

    final = pl.concat([positions, cash_row])

    return Positions(data=final)


def _calculate_trades(current: Positions, target: Positions) -> pl.DataFrame:
    """Calculate trades needed to move from current to target."""
    current_df = current.data.select(["trading_item_id", "quantity"]).rename({"quantity": "current_qty"})
    target_df = target.data.select(["trading_item_id", "quantity", "price"]).rename({"quantity": "target_qty"})

    trades = current_df.join(target_df, on="trading_item_id", how="outer").with_columns([
        pl.col("current_qty").fill_null(0),
        pl.col("target_qty").fill_null(0),
    ]).with_columns([
        (pl.col("target_qty") - pl.col("current_qty")).alias("trade_qty"),
    ]).filter(pl.col("trade_qty") != 0)

    return trades
```

### 6.5 EndOfDayHandler

Finalizes the day: calculates returns, stores results.

```python
def make_end_of_day_handler() -> HandlerSpec:
    """Create handler for end-of-day processing.

    Responsibilities:
    1. Calculate daily return
    2. Store portfolio value in history
    3. Clear iteration state for next day
    4. No events emitted (terminal handler)
    """

    def handle(event: EndOfDayEvent, context: Context) -> tuple[Context, list[Event]]:
        as_of_date = event.timestamp

        # Calculate daily return
        current_value = context.persistent.positions.total_value()
        previous_positions = context.persistent.previous_positions

        if previous_positions is not None:
            previous_value = previous_positions.total_value()
            daily_return = (current_value - previous_value) / previous_value
        else:
            daily_return = 0.0

        # Store in history
        context = context.with_persistent(
            daily_values=(*context.persistent.daily_values, (as_of_date, current_value))
        )

        # Terminal: no events emitted
        return context, []

    return HandlerSpec(
        name="end_of_day",
        consumes=EndOfDayEvent,
        produces=(),
        handler=handle,
    )
```

---

## 7. The Backtest Loop

### 7.1 Two-Level Structure

```
OUTER LOOP: Iterate over trading days
    INNER LOOP: Process all events for today via priority queue
```

```python
import heapq
from datetime import date
from typing import Iterator


def run_backtest(
    context: Context,
    handlers: list[HandlerSpec],
    dates: Iterator[date],
) -> Context:
    """Run the event-driven backtest.

    Args:
        context: Initial context with config, registry, and initial positions
        handlers: List of handler specifications
        dates: Iterator over trading dates

    Returns:
        Final context with all results
    """
    # Create dispatch function
    dispatch = create_dispatch(handlers)

    # Outer loop: iterate over trading days
    for as_of_date in dates:
        # Reset iteration state for new day
        context = context.with_iteration(
            as_of_date=as_of_date,
            selection=None,
            desired_weights=None,
            trades_executed=None,
        )

        # Initialize event queue with MarketDataEvent
        queue: list[Event] = [MarketDataEvent(timestamp=as_of_date)]
        heapq.heapify(queue)

        # Inner loop: process all events for today
        while queue:
            event = heapq.heappop(queue)

            # Dispatch event to handlers
            context, new_events = dispatch(event, context)

            # Add new events to queue (same-day only; future events would go elsewhere)
            for new_event in new_events:
                if new_event.timestamp == as_of_date:
                    heapq.heappush(queue, new_event)
                else:
                    # Future event scheduling (Phase 2+)
                    pass

    return context
```

### 7.2 Predict Policy

```python
def make_monthly_predict_policy(calendar: Calendar) -> Callable[[date], bool]:
    """Create policy: predict on month-end dates only."""
    month_ends = set(calendar.month_end_dates())

    def should_predict(as_of_date: date) -> bool:
        return as_of_date in month_ends

    return should_predict


def make_weekly_predict_policy(calendar: Calendar) -> Callable[[date], bool]:
    """Create policy: predict on week-end dates only."""
    week_ends = set(calendar.week_end_dates())

    def should_predict(as_of_date: date) -> bool:
        return as_of_date in week_ends

    return should_predict
```

---

## 8. Putting It All Together

### 8.1 Complete Example

```python
from datetime import date

def run_momentum_backtest(config_path: str) -> Context:
    """Run a complete momentum backtest."""

    # 1. Load configuration
    config = load_config(config_path)

    # 2. Create data registry
    registry = create_registry(config.data)

    # 3. Create prediction policy
    calendar = create_calendar(config.calendar)
    predict_policy = make_monthly_predict_policy(calendar)

    # 4. Create handlers
    handlers = [
        make_market_data_handler(predict_policy),
        make_signal_handler(config.selection),
        make_portfolio_handler(config.sizing),
        make_execution_handler(),
        make_end_of_day_handler(),
    ]

    # 5. Initialize context
    initial_positions = create_cash_positions(config.initial_capital)
    context = Context(
        config=config,
        registry=registry,
        iteration=IterationState(as_of_date=config.start_date),
        persistent=PersistentState(positions=initial_positions),
    )

    # 6. Generate date range
    dates = calendar.trading_dates(config.start_date, config.end_date)

    # 7. Run backtest
    final_context = run_backtest(context, handlers, dates)

    return final_context


# Usage
if __name__ == "__main__":
    result = run_momentum_backtest("configs/momentum.yaml")

    # Access results
    print(f"Final AUM: ${result.persistent.positions.total_value():,.0f}")
    print(f"Total days: {len(result.persistent.daily_values)}")
```

### 8.2 Configuration File

```yaml
# configs/momentum.yaml

data:
  prices_path: "data/prices.parquet"
  features_path: "data/features.parquet"
  universes_path: "data/universes.parquet"
  returns_path: "data/returns.parquet"

calendar:
  type: "us_equity"

start_date: "2020-01-01"
end_date: "2023-12-31"

initial_capital: 1000000.0

selection:
  method: "top_fractile"
  column: "momentum_12m_1m"
  value: 0.1
  ascending: false

sizing:
  method: "equal_weight"
```

---

## 9. Testing Strategy

### 9.1 Unit Test Handlers

Each handler is a pure function - trivial to test:

```python
def test_signal_handler_with_selection():
    """Signal handler emits PortfolioConstructionEvent when selection exists."""
    config = SelectionConfig(method="top_fractile", column="momentum", value=0.1)
    handler_spec = make_signal_handler(config)

    # Create test context with features
    context = create_test_context_with_features(n_securities=100)
    event = SignalGenerationEvent(timestamp=date(2024, 1, 31))

    # Call handler
    new_context, events = handler_spec.handler(event, context)

    # Verify
    assert new_context.iteration.selection is not None
    assert len(new_context.iteration.selection) == 10  # 10% of 100
    assert len(events) == 1
    assert isinstance(events[0], PortfolioConstructionEvent)


def test_signal_handler_empty_selection():
    """Signal handler emits EndOfDayEvent when selection is empty."""
    config = SelectionConfig(method="threshold", column="momentum", value=999.0)  # Impossible threshold
    handler_spec = make_signal_handler(config)

    context = create_test_context_with_features(n_securities=100)
    event = SignalGenerationEvent(timestamp=date(2024, 1, 31))

    new_context, events = handler_spec.handler(event, context)

    assert new_context.iteration.selection is None or len(new_context.iteration.selection) == 0
    assert len(events) == 1
    assert isinstance(events[0], EndOfDayEvent)
```

### 9.2 Integration Test Event Flow

```python
def test_full_trading_day_flow():
    """Test complete event flow for a trading day."""
    handlers = [
        make_market_data_handler(lambda d: True),  # Always predict
        make_signal_handler(SelectionConfig(...)),
        make_portfolio_handler(SizingConfig(...)),
        make_execution_handler(),
        make_end_of_day_handler(),
    ]

    dispatch = create_dispatch(handlers)
    context = create_test_context()

    # Start with MarketDataEvent
    event = MarketDataEvent(timestamp=date(2024, 1, 31))
    events_processed = [type(event).__name__]

    # Process until no more events
    queue = [event]
    while queue:
        event = queue.pop(0)
        context, new_events = dispatch(event, context)
        for e in new_events:
            events_processed.append(type(e).__name__)
            queue.append(e)

    # Verify event chain
    assert events_processed == [
        "MarketDataEvent",
        "SignalGenerationEvent",
        "PortfolioConstructionEvent",
        "TradeExecutionEvent",
        "EndOfDayEvent",
    ]
```

### 9.3 Property-Based Testing

```python
from hypothesis import given, strategies as st

@given(st.lists(st.floats(min_value=0.01, max_value=100.0), min_size=10, max_size=100))
def test_equal_weight_sums_to_one(prices):
    """Equal weight sizing always produces weights summing to 1."""
    config = SizingConfig(method="equal_weight")
    selected = pl.DataFrame({
        "trading_item_id": list(range(len(prices))),
        "price": prices,
    })

    weights = _apply_sizing(selected, None, config, None, date.today())

    assert abs(weights["weight"].sum() - 1.0) < 1e-10
```

---

## 10. Extension Points

### 10.1 Adding New Event Types

```python
# 1. Define the event
@dataclass(frozen=True)
class RiskAlertEvent(Event):
    """Risk limit breach detected."""
    alert_type: str
    security_id: int | None = None
    priority: EventPriority = field(default=EventPriority.MONITORING_ALERT, compare=True)

# 2. Create handler
def make_risk_monitor_handler(config: RiskConfig) -> HandlerSpec:
    def handle(event: TradeExecutionEvent, context: Context) -> tuple[Context, list[Event]]:
        # Check risk limits after trades
        violations = check_risk_limits(context, config)

        if violations:
            return context, [
                RiskAlertEvent(
                    timestamp=event.timestamp,
                    alert_type=v.type,
                    security_id=v.security_id,
                )
                for v in violations
            ]
        return context, []

    return HandlerSpec(
        name="risk_monitor",
        consumes=TradeExecutionEvent,
        produces=(RiskAlertEvent,),
        handler=handle,
    )

# 3. Add to handler list
handlers = [
    ...,
    make_execution_handler(),
    make_risk_monitor_handler(risk_config),  # New!
    make_risk_response_handler(),             # Handles RiskAlertEvent
    make_end_of_day_handler(),
]
```

### 10.2 Adding New Sizing Methods

```python
# Register new sizing method
def _apply_sizing(selected, current_weights, config, registry, as_of_date):
    if config.method == "mean_variance":
        returns = registry.get("returns", end_date=as_of_date)
        cov_matrix = calculate_covariance(returns, config.params)
        expected_returns = calculate_expected_returns(returns, config.params)

        # Optimize
        weights = mean_variance_optimize(
            expected_returns,
            cov_matrix,
            config.params.get("target_return"),
        )

        return pl.DataFrame({
            "trading_item_id": selected["trading_item_id"],
            "weight": weights,
        })

    # ... existing methods
```

### 10.3 Adding Callbacks (Observation Only)

For logging/metrics that don't affect flow:

```python
@dataclass
class CallbackManager:
    """Observe events without affecting flow."""
    callbacks: list[Callable[[Event, Context], None]]

    def notify(self, event: Event, context: Context) -> None:
        for callback in self.callbacks:
            callback(event, context)


# Modify dispatch to notify callbacks
def create_dispatch_with_callbacks(
    handlers: list[HandlerSpec],
    callbacks: CallbackManager,
) -> Callable[[Event, Context], tuple[Context, list[Event]]]:
    base_dispatch = create_dispatch(handlers)

    def dispatch(event: Event, context: Context) -> tuple[Context, list[Event]]:
        callbacks.notify(event, context)  # Observe only
        return base_dispatch(event, context)

    return dispatch
```

---

## Summary

| Component | Purpose |
|-----------|---------|
| **Context** | Immutable state container passed through all handlers |
| **Event** | Immutable message triggering handler execution |
| **Handler** | Pure function `(event, context) → (context, events)` |
| **Dispatch** | Routes events to handlers, validates DAG |
| **Registry** | Lazy, cached data access |
| **Loop** | Outer (days) + inner (events) iteration |

**Key FP Principles Applied:**
- Immutable data structures throughout
- Pure handler functions with no side effects
- Explicit state passing via Context
- Composition over inheritance
- Data-driven configuration

This architecture is:
- **Testable**: Pure functions are trivial to unit test
- **Debuggable**: No hidden state mutations
- **Extensible**: Add new events/handlers without changing core loop
- **Maintainable**: Clear boundaries between components
