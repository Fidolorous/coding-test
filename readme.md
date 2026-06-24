### Technical Interview Tasks

Interview has three tasks. Feel free to work on them in any order.
You will be asked to present the solution during the 2nd round of the interview.
Feel free to use any open source library or tools to accomplish the tasks if you think it is appropriate.
You can also use publicly available coding assistants such as Open Code, Google Antigravity etc.

### Task 1 – Python

Pandas test here: ```./01_Python_test.py```

### Task 2 – ETL

ETL test here: ```./02_ETL_test.py```

### Task 3 – Data Modelling

Data modelling ETL test here: ```./03_data_modelling_test.py```

Gergely's comments:

"While reviewing Task 3, I noticed the original setup required an importlib workaround because the file name started with a number. To prioritize clean architecture and long-term maintainability, I restructured the project. I moved the reusable data scripts into a modules directory and renamed them to follow standard Python conventions. This allows for standard, readable import statements and makes the system much easier to extend in the future."