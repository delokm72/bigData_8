## Repository Structure Evidence

Tree output or screenshot:


## Series Configuration

Configured series:

-
-

Why these two series were selected:


## Backfill Evidence

Command used:


Was backfill run locally or through GitHub Actions manual dispatch?


Normalized data first 5 rows:


Metadata after backfill:


Success flag visible:


## Refresh Evidence

Command or workflow mode used:


Successful append run:


Skipped run:


Reason for skipped run:


## GitHub Actions Evidence

Workflow file path:


Schedule used:


Manual dispatch modes available:

-

Secrets configured:

-
-

GitHub Actions run URL or screenshot:


## Monitoring Log Evidence

Printed log file after two or more runs:


## Quality Check Proof

Code snippet or file reference:


Log line showing quality check passed or warned:


## Connection to Previous Modules

Complete the table:

| Previous module | How Module 8 uses or extends it |
| --------------- | ------------------------------- |
| Module 2: Data storage formats | |
| Module 3: ETL and ELT | |
| Module 4: Kafka streaming | |
| Module 5: Spark batch and streaming | |
| Module 6: SQL and NoSQL | |
| Module 7: Airflow orchestration | |

## Reflection

Answer the questions:

1. What does GitHub Actions automate that Airflow did not cover in this course project?


2. Why should credentials be stored in GitHub Secrets instead of `series.json`?


3. Why does the refresh script need metadata from previous runs?


4. What is the difference between a failed run and a skipped run?


5. What monitoring fields would you add for a production pipeline?


6. What should happen if the quality check fails for one series but passes for another?
