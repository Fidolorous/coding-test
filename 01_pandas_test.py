import pandas as pd #first I created a virtualenv for the whole project and installed pandas library to it

def get_test_data(): #this given function basically returns all the ingredients we need to create a table

    # Columns represent years
    column_header = ['2019','2020',	'2021',	'2022',	'2023',	'2024',	'2025']

    # Rows represent Spending Technology Categories
    row_header = ['Business Services', 'Hardware', 'IT Services', 'Software', 'Telecom Services']

    # Each row in the matrix below represent one Technology and each column one Year of data
    test_data = [
        [477.471,	 484.593,	 518.988,	 572.115,	 640.693,	 720.916,	 814.72],
        [2597.189,	2701.082,	3149.978,	3320.256,	3392.421,	3438.651,	3467.47],
        [2600.082,	2628.529,	2896.001,	3286.340,	    None,	4215.841,	4787.348],
        [1556.779,	1654.627,	1831.514,	2025.143,	2237.725,	2481.181,	2762.201],
        [3188.570,	3201.79,	3242.249,	    None,   3355.419,	3402.868,	3444.409]
    ]

    return column_header, row_header, test_data

def main():
    # Main task: propose a solution how to aproximate the mising points

    # 1. in our main function we assign 3 empty lists to the get_test_data function in order to get the provided data from the function
    column_header, row_header, test_data = get_test_data()
    
    # 2. We create our data frame, we could specifically label data=test_data but if we start without label Pandas will automatically assume its our core data, but it must be first
    # This will convert our 3 seperate lists into one spreadsheet basically
    df = pd.DataFrame(test_data, columns=column_header, index=row_header)
    
    # This is to ensure the original data looks correct in our dataframe
    print("Original Data with Missing Values:")
    print(df)

    # 3. interpolation is the process of estimating an unknown value that falls between known values
    # since each row is a yearly time series with upward trend, we can approximate the missing points by interpolating along the year
    # axis per category. Linear interpolation assumes steady, constant growth, so it simply draws a straight line between the two known years and picks the exact mathematical midpoint. 
    filled = df.interpolate(axis=1, method="linear") #axis=0 would go up and down, we need axis=1 to go from left to right

    print("\nApproximated Data(missing points filled):")
    #rounding to 3 decimal places chops off unneccesary trailing numbers
    print(filled.round(3))

    return filled



if __name__ == "__main__":
    main()
