# Use the result of the task 01_pandas_test.py

# 01. According to the lead analyst, the overal size of the IT market is set - i.e. the overall sum of the forecasted values of all segments per year should stay the same.
# The lead analyst also provided a new forecast for the segment "Hardware" - this segment should be increased by 10% in all periods.
# As we have to increase Hardware by 10% in all periods, we have to decrease the other segments proportionally so the overall sum by year stays the same.

# - Implement the solution using Python
# - The implementation should address key areas, although a production-ready implementation is not mandatory.
# - Describe how you would validate the result of the calculation after the development
# - Consider how to design the algorithm and data structures in a way so that it is easy to maintain and extend in the future or to integrate it into a larger system



import importlib.util
from pathlib import Path

import pandas as pd

def _load_task1_forecast() -> pd.DataFrame:
    """Reuse task 1's gap-filled DataFrame instead of duplicating the data."""
    
    # Python generally does not allow you to use standard `import` statements for 
    # files that start with a number (e.g., `import 01_pandas_test` will throw a SyntaxError).
    # This block uses importlib to bypass that rule and load the file manually.
    
    # Get the exact file path of the script we want to import
    module_path = Path(__file__).with_name("01_pandas_test.py")
    
    # Create a "spec" (specification) that tells Python how to find and load this specific file
    spec = importlib.util.spec_from_file_location("pandas_test", module_path)
    
    # Create an empty module object based on that spec
    module = importlib.util.module_from_spec(spec)
    
    # Actually execute the code inside that file to populate our empty module
    spec.loader.exec_module(module)

    # Now we can use functions from that file just like a normal import!
    column_header, row_header, test_data = module.get_test_data()
    
    # Rebuild the dataframe from the imported data
    df = pd.DataFrame(test_data, index=row_header, columns=column_header)
    
    # Fill in any missing gaps (NaN values) using linear interpolation across the columns (years)
    return df.interpolate(axis=1, method="linear")


def rebalance_segment(forecast: pd.DataFrame, segment: str, growth_rate: float) -> pd.DataFrame:
    """Boost one segment by ``growth_rate`` while keeping each year's total fixed."""
    
    # Safety check: ensure the segment we want to boost actually exists in the data
    if segment not in forecast.index:
        raise KeyError(f"Segment {segment!r} not found in forecast")

    # Always work on a copy of the dataframe so we don't accidentally mutate the original data
    result = forecast.copy()
    
    # Create a list of all segments EXCEPT the one we are boosting
    others = result.index.difference([segment])

    # Calculate the new, boosted values for our target segment (e.g., original * 1.10)
    boosted = forecast.loc[segment] * (1 + growth_rate)
    
    # Calculate exactly how much value we "added" to the target segment for each year.
    # This is the amount we need to "steal" from the other segments to keep the total flat.
    delta = boosted - forecast.loc[segment]            

    # Sum up the total value of all the *other* segments for each year
    others_total = forecast.loc[others].sum()          

    # Edge Case 1: If the other segments total 0, we can't steal from them without going negative.
    if (others_total == 0).any():
        raise ZeroDivisionError(
            "Cannot rebalance a year where the non-boosted segments sum to zero"
        )
        
    # Edge Case 2: If the amount we need to steal (delta) is larger than what the others have, crash.
    if ((others_total - delta) < 0).any():
        raise ValueError(
            "Boost is too large: other segments cannot absorb it without going negative"
        )

    # Math: Figure out the new percentage scale for the remaining segments.
    # Formula: (What they have left after we steal the delta) / (What they started with)
    scale = (others_total - delta) / others_total      
    
    # Apply the newly boosted row to our target segment
    result.loc[segment] = boosted
    
    # Shrink all the other segments by multiplying them by the scale factor we just calculated
    result.loc[others] = forecast.loc[others].mul(scale, axis=1)

    return result


def validate(original: pd.DataFrame, adjusted: pd.DataFrame, segment: str, growth_rate: float) -> None:
    """Assert the business rules actually hold."""
    
    # Get the list of non-boosted segments again
    others = original.index.difference([segment])

    # 1. Yearly totals unchanged.
    # rtol=1e-9 allows for a microscopic margin of error. This is required because floating-point 
    # math in programming (like 0.1 + 0.2) can sometimes result in 0.30000000000000004.
    pd.testing.assert_series_equal(
        original.sum(), adjusted.sum(), check_names=False, rtol=1e-9
    )

    # 2. Boosted segment is exactly +growth_rate.
    # Prove that the math we did on the target segment was applied perfectly
    pd.testing.assert_series_equal(
        adjusted.loc[segment],
        original.loc[segment] * (1 + growth_rate),
        check_names=False,
        rtol=1e-9,
    )

    # 3. The other segments keep their relative proportions to each other.
    # E.g., if Segment A was twice as big as Segment B before the shrink, it must still be twice as big after.
    orig_mix = original.loc[others] / original.loc[others].sum()
    adj_mix = adjusted.loc[others] / adjusted.loc[others].sum()
    pd.testing.assert_frame_equal(orig_mix, adj_mix, rtol=1e-9)

    # 4. No negative values introduced.
    # The .all().all() checks every single cell in the entire 2D DataFrame.
    assert (adjusted >= 0).all().all(), "Adjustment produced negative values"

    # If the script hasn't crashed from an assertion error by this line, all rules passed!
    print("Validation passed: totals preserved, +10% applied, mix preserved, no negatives.")


def main() -> None:
    segment = "Hardware"
    growth_rate = 0.10

    forecast = _load_task1_forecast()
    adjusted = rebalance_segment(forecast, segment, growth_rate)

    print("Original forecast:")
    print(forecast.round(3))
    print(f"\nAdjusted forecast ({segment} +{growth_rate:.0%}, yearly totals fixed):")
    print(adjusted.round(3))

    print("\nYearly totals (before vs after):")
    comparison = pd.DataFrame({"before": forecast.sum(), "after": adjusted.sum()})
    comparison["change"] = (comparison["after"] - comparison["before"]).round(6)
    print(comparison.round(3))

    # Per-segment movement: absolute amount shifted and % change, per year.
    # The boosted segment is +growth_rate everywhere; the rest absorb it and so
    # show small negative % changes that differ year to year.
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
    validate(forecast, adjusted, segment, growth_rate)


if __name__ == "__main__":
    main()
