# Use the result of the task 01_pandas_test.py

# 01. According to the lead analyst, the overal size of the IT market is set - i.e. the overall sum of the forecasted values of all segments per year should stay the same.
# The lead analyst also provided a new forecast for the segment "Hardware" - this segment should be increased by 10% in all periods.
# As we have to increase Hardware by 10% in all periods, we have to decrease the other segments proportionally so the overall sum by year stays the same.

# - Implement the solution using Python
# - The implementation should address key areas, although a production-ready implementation is not mandatory.
# - Describe how you would validate the result of the calculation after the development
# - Consider how to design the algorithm and data structures in a way so that it is easy to maintain and extend in the future or to integrate it into a larger system


# Import the master pipeline function from your clean module
from modules.data_modeling import run_modeling_pipeline

# Define your business requirements (Configuration)
SEGMENT_TO_BOOST = "Hardware"
GROWTH_RATE = 0.10

def main():
    print("Starting Task 3: Zero-Sum Market Rebalancing...\n")
    
    # Run the entire pipeline using your defined configuration
    run_modeling_pipeline(
        segment=SEGMENT_TO_BOOST, 
        growth_rate=GROWTH_RATE
    )

if __name__ == "__main__":
    main()