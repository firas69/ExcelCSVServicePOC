"""Business alerts for one finance-eligible pair. Caller owns the Decimal context."""


def _risk_flags(old, new, sell, days, thresholds):
    flags = []
    if new > sell:
        flags.append("negative_margin")
    if sell - new < thresholds.low_margin * sell:
        flags.append("low_margin")
    if old and new - old > thresholds.large_cost_increase * old:
        flags.append("large_cost_increase")
    if days is not None and days > thresholds.long_lead_time:
        flags.append("long_lead_time")
    return tuple(flags)
