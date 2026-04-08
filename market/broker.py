"""Broker interface — wraps Alpaca API for order execution."""

from datetime import datetime

from utils.logger import get_logger
from utils.risk_manager import can_agent_trade, check_post_trade_thresholds
from utils.state_manager import (
    get_daily_state,
    get_today_trades,
    increment_cumulative_pnl,
    increment_daily_metrics,
    log_trade,
    update_daily_state,
)
import config

logger = get_logger("broker")

try:
    from alpaca.trading.client import TradingClient
    from alpaca.trading.requests import (
        MarketOrderRequest,
        LimitOrderRequest,
        GetOrdersRequest,
    )
    from alpaca.trading.enums import OrderSide, TimeInForce, QueryOrderStatus
    ALPACA_AVAILABLE = True
except ImportError:
    ALPACA_AVAILABLE = False
    logger.warning("alpaca-py not installed — broker running in SIMULATION mode")


class Broker:
    """Unified broker interface with Alpaca backend and simulation fallback."""

    def __init__(self):
        self._sim = not ALPACA_AVAILABLE or not config.ALPACA_API_KEY
        if not self._sim:
            try:
                self._client = TradingClient(
                    api_key=config.ALPACA_API_KEY,
                    secret_key=config.ALPACA_SECRET_KEY,
                    paper=True,
                )
                logger.info("Connected to Alpaca paper trading account")
            except Exception as exc:
                logger.error("Alpaca connection failed: %s — falling back to simulation", exc)
                self._sim = True
        if self._sim:
            logger.info("Broker running in SIMULATION mode (no real orders)")
            self._sim_portfolio = {"cash": 100_000.0, "positions": {}}

    # ── Account info ───────────────────────────────────────────────────────────

    def get_account(self) -> dict:
        if self._sim:
            positions_value = sum(
                pos["qty"] * pos["current_price"]
                for pos in self._sim_portfolio["positions"].values()
            )
            total = self._sim_portfolio["cash"] + positions_value
            return {
                "cash": self._sim_portfolio["cash"],
                "portfolio_value": total,
                "buying_power": self._sim_portfolio["cash"],
                "simulation": True,
            }
        try:
            acct = self._client.get_account()
            return {
                "cash": float(acct.cash),
                "portfolio_value": float(acct.portfolio_value),
                "buying_power": float(acct.buying_power),
                "equity": float(acct.equity),
            }
        except Exception as exc:
            logger.error("get_account failed: %s", exc)
            return {"error": str(exc)}

    def get_positions(self) -> list[dict]:
        if self._sim:
            return [
                {"symbol": sym, **pos}
                for sym, pos in self._sim_portfolio["positions"].items()
            ]
        try:
            positions = self._client.get_all_positions()
            return [
                {
                    "symbol": p.symbol,
                    "qty": float(p.qty),
                    "avg_entry_price": float(p.avg_entry_price),
                    "current_price": float(p.current_price),
                    "market_value": float(p.market_value),
                    "unrealized_pl": float(p.unrealized_pl),
                    "unrealized_plpc": float(p.unrealized_plpc),
                    "side": p.side.value,
                }
                for p in positions
            ]
        except Exception as exc:
            logger.error("get_positions failed: %s", exc)
            return []

    # ── Order execution ────────────────────────────────────────────────────────

    def place_market_order(
        self,
        symbol: str,
        qty: float,
        side: str,  # "buy" or "sell"
        strategy: str = "unknown",
        reason: str = "",
    ) -> dict:
        """Submit a market order and record it."""
        side_enum = "buy" if side.lower() == "buy" else "sell"
        logger.info("ORDER %s %s qty=%.4f [%s] %s", side_enum.upper(), symbol, qty, strategy, reason)
        estimated_price = self._estimate_price(symbol)
        estimated_notional = abs(float(qty) * float(estimated_price))

        if side_enum == "buy":
            allowed, blocked_reason = can_agent_trade(strategy, order_notional=estimated_notional)
            if not allowed:
                result = {
                    "symbol": symbol,
                    "qty": qty,
                    "side": side_enum,
                    "type": "market",
                    "strategy": strategy,
                    "reason": reason,
                    "status": "rejected",
                    "error": blocked_reason,
                    "submitted_at": datetime.now().isoformat(),
                }
                log_trade(result)
                return result

        result: dict = {
            "symbol": symbol,
            "qty": qty,
            "side": side_enum,
            "type": "market",
            "strategy": strategy,
            "reason": reason,
            "submitted_at": datetime.now().isoformat(),
        }

        if self._sim:
            result.update(self._simulate_market_order(symbol, qty, side_enum, strategy))
        else:
            try:
                order_side = OrderSide.BUY if side_enum == "buy" else OrderSide.SELL
                req = MarketOrderRequest(
                    symbol=symbol,
                    qty=qty,
                    side=order_side,
                    time_in_force=TimeInForce.DAY,
                )
                order = self._client.submit_order(req)
                result.update({
                    "order_id": str(order.id),
                    "status": order.status.value,
                    "filled_avg_price": float(order.filled_avg_price or 0),
                })
            except Exception as exc:
                logger.error("Order failed %s %s: %s", side_enum, symbol, exc)
                result["error"] = str(exc)

        log_trade(result)
        if not result.get("error") and result.get("status") in {"filled", "accepted", "new"}:
            filled_price = float(result.get("filled_avg_price") or estimated_price or 0.0)
            traded_notional = abs(float(qty) * filled_price)
            realized_pnl = float(result.get("realized_pnl_delta", self._calculate_realized_pnl(result)))
            result["notional"] = traded_notional
            result["realized_pnl_delta"] = realized_pnl
            increment_daily_metrics(strategy, notional_delta=traded_notional, pnl_delta=realized_pnl)
            if realized_pnl:
                increment_cumulative_pnl(realized_pnl)
        self._update_state_on_trade(result)
        check_post_trade_thresholds(strategy)
        return result

    def close_all_positions(self) -> list[dict]:
        """Close every open position (called before market close)."""
        logger.info("Closing all open positions")
        results = []
        if self._sim:
            for sym, pos in list(self._sim_portfolio["positions"].items()):
                r = self.place_market_order(sym, pos["qty"], "sell", "eod_close", "End-of-day close")
                results.append(r)
        else:
            try:
                self._client.close_all_positions(cancel_orders=True)
                logger.info("All positions closed via Alpaca")
                results.append({"status": "all_closed"})
            except Exception as exc:
                logger.error("close_all_positions failed: %s", exc)
                results.append({"error": str(exc)})
        return results

    def get_open_orders(self) -> list[dict]:
        if self._sim:
            return []
        try:
            orders = self._client.get_orders(GetOrdersRequest(status=QueryOrderStatus.OPEN))
            return [{"order_id": str(o.id), "symbol": o.symbol, "qty": float(o.qty), "side": o.side.value} for o in orders]
        except Exception as exc:
            logger.error("get_open_orders failed: %s", exc)
            return []

    def cancel_all_orders(self) -> None:
        if not self._sim:
            try:
                self._client.cancel_orders()
                logger.info("All open orders cancelled")
            except Exception as exc:
                logger.error("cancel_all_orders failed: %s", exc)

    # ── Simulation helpers ─────────────────────────────────────────────────────

    def _simulate_market_order(self, symbol: str, qty: float, side: str, strategy: str) -> dict:
        """Fake fill at a pseudo-price for simulation."""
        import random
        price = 100.0 + random.uniform(-50, 200)  # placeholder; real impl fetches live quote
        try:
            from market.data_provider import get_quote
            q = get_quote(symbol)
            price = q.get("price", price)
        except Exception:
            pass

        cost = price * qty
        if side == "buy":
            self._sim_portfolio["cash"] -= cost
            pos = self._sim_portfolio["positions"].get(symbol, {"qty": 0, "avg_price": 0.0, "current_price": price, "strategy": strategy})
            total_qty = pos["qty"] + qty
            pos["avg_price"] = (pos["avg_price"] * pos["qty"] + price * qty) / total_qty if total_qty else price
            pos["qty"] = total_qty
            pos["current_price"] = price
            self._sim_portfolio["positions"][symbol] = pos
        else:
            pos = self._sim_portfolio["positions"].pop(symbol, {"qty": qty, "avg_price": price})
            pnl = (price - pos["avg_price"]) * qty
            self._sim_portfolio["cash"] += cost
            logger.info("SIM PnL for %s: $%.2f", symbol, pnl)

        return {
            "order_id": f"SIM-{datetime.now().timestamp():.0f}",
            "status": "filled",
            "filled_avg_price": price,
            "realized_pnl_delta": pnl if side == "sell" else 0.0,
            "simulation": True,
        }

    def _estimate_price(self, symbol: str) -> float:
        try:
            from market.data_provider import get_quote
            q = get_quote(symbol)
            return float(q.get("price", 0.0) or 0.0)
        except Exception:
            return 0.0

    def _calculate_realized_pnl(self, trade: dict) -> float:
        if trade.get("side") != "sell":
            return 0.0
        try:
            state = get_daily_state()
            lot = state.get("position_cost_basis", {}).get(trade["symbol"], {})
            lot_qty = float(lot.get("qty", 0.0))
            avg_price = float(lot.get("avg_price", 0.0))
            qty = min(float(trade.get("qty", 0.0)), lot_qty)
            sell_price = float(trade.get("filled_avg_price", 0.0))
            if qty <= 0 or avg_price <= 0:
                return 0.0
            return (sell_price - avg_price) * qty
        except Exception:
            return 0.0

    def _update_state_on_trade(self, trade: dict) -> None:
        """Reflect a completed trade in daily state."""
        try:
            state = get_daily_state()
            state_update: dict = {}
            positions = self.get_positions()
            state_update["open_positions"] = {
                p["symbol"]: {
                    "qty": p.get("qty", 0),
                    "avg_price": p.get("avg_entry_price", p.get("avg_price", 0)),
                    "strategy": trade.get("strategy"),
                }
                for p in positions
            }
            lot_book = state.get("position_cost_basis", {})
            symbol = trade.get("symbol")
            qty = float(trade.get("qty", 0.0) or 0.0)
            price = float(trade.get("filled_avg_price", 0.0) or 0.0)
            side = trade.get("side")

            if symbol and price > 0 and trade.get("status") != "rejected":
                lot = lot_book.get(symbol, {"qty": 0.0, "avg_price": 0.0})
                if side == "buy":
                    old_qty = float(lot.get("qty", 0.0))
                    new_qty = old_qty + qty
                    if new_qty > 0:
                        lot["avg_price"] = ((old_qty * float(lot.get("avg_price", 0.0))) + (qty * price)) / new_qty
                        lot["qty"] = new_qty
                        lot_book[symbol] = lot
                elif side == "sell":
                    remain = float(lot.get("qty", 0.0)) - qty
                    if remain <= 0:
                        lot_book.pop(symbol, None)
                    else:
                        lot["qty"] = remain
                        lot_book[symbol] = lot

            state_update["position_cost_basis"] = lot_book
            state_update["trade_count"] = len(get_today_trades())
            update_daily_state(state_update)
        except Exception as exc:
            logger.debug("State update after trade failed: %s", exc)
