import pandas as pd
from modules.pandas_test_modules import get_gap_filled_forecast

def rebalance_segment(forecast: pd.DataFrame, segment: str, growth_rate: float) -> pd.DataFrame:
    """Boost one segment by ``growth_rate`` while keeping each year's total fixed."""
    if segment not in forecast.index:
        raise KeyError(f"Segment {segment!r} not found in forecast")

    result = forecast.copy()
    others = result.index.difference([segment])
    boosted = forecast.loc[segment] * (1 + growth_rate)
    delta = boosted - forecast.loc[segment]            
    others_total = forecast.loc[others].sum()          

    if (others_total == 0).any():
        raise ZeroDivisionError("Cannot rebalance a year where the non-boosted segments sum to zero")
        
    if ((others_total - delta) < 0).any():
        raise ValueError("Boost is too large: other segments cannot absorb it without going negative")

    scale = (others_total - delta) / others_total      
    result.loc[segment] = boosted
    result.loc[others] = forecast.loc[others].mul(scale, axis=1)

    return result

def validate(original: pd.DataFrame, adjusted: pd.DataFrame, segment: str, growth_rate: float) -> None:
    """Assert the business rules actually hold."""
    others = original.index.difference([segment])

    pd.testing.assert_series_equal(original.sum(), adjusted.sum(), check_names=False, rtol=1e-9)
    pd.testing.assert_series_equal(
        adjusted.loc[segment],
        original.loc[segment] * (1 + growth_rate),
        check_names=False,
        rtol=1e-9,
    )

    orig_mix = original.loc[others] / original.loc[others].sum()
    adj_mix = adjusted.loc[others] / adjusted.loc[others].sum()
    pd.testing.assert_frame_equal(orig_mix, adj_mix, rtol=1e-9)

    assert (adjusted >= 0).all().all(), "Adjustment produced negative values"
    print("Validation passed: totals preserved, +10% applied, mix preserved, no negatives.")

def run_modeling_pipeline(segment: str, growth_rate: float) -> None:
    """Orchestrates the modeling task, prints the dashboard, and validates the math."""
    
    # 1. Fetch the clean data from Task 1
    forecast = get_gap_filled_forecast()
    
    # 2. Run the math engine
    adjusted = rebalance_segment(forecast, segment, growth_rate)

    # 3. Print the terminal dashboard
    print("Original forecast:")
    print(forecast.round(3))
    print(f"\nAdjusted forecast ({segment} +{growth_rate:.0%}, yearly totals fixed):")
    print(adjusted.round(3))

    print("\nYearly totals (before vs after):")
    comparison = pd.DataFrame({"before": forecast.sum(), "after": adjusted.sum()})
    comparison["change"] = (comparison["after"] - comparison["before"]).round(6)
    print(comparison.round(3))

    abs_change = adjusted - forecast
    pct_change = (abs_change / forecast) * 100

    print(f"\nAbsolute change per segment per year (adjusted - original):")
    print(abs_change.round(3))
    print(f"\nPercent change per segment per year (%):")
    print(pct_change.round(3))

    print("\nSanity check - amount given to Hardware == amount taken from the rest (per year):")
    redistribution = pd.DataFrame(
        {
            f"{segment} gained": abs_change.loc[segment],
            "others released": -abs_change.drop(index=segment).sum(),
        }
    )
    print(redistribution.round(6))
    print()
    
    # 4. Prove the math is correct
    validate(forecast, adjusted, segment, growth_rate)