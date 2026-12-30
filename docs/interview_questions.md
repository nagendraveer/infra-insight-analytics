# InfraInsight – Interview Questions & Answers

> 40 project-specific questions with clear, professional answers suitable for a Data Analyst internship interview.

---

## 1. Explain your project.

InfraInsight is an IT infrastructure analytics platform that analyses server monitoring data to detect failures, measure downtime, identify anomalies, map service dependencies and estimate the financial impact of outages. It is built with Python, Pandas, Scikit-learn, NetworkX and Streamlit, and presents results through an 8-page interactive dashboard.

---

## 2. Why did you choose this project?

I wanted to demonstrate end-to-end data analytics skills — data generation, cleaning, SQL, statistical analysis, machine learning and business impact — in a single project. Infrastructure monitoring is a real-world problem that every company faces, which makes it relevant for interviews.

---

## 3. What business problem does it solve?

IT teams struggle to answer: which servers fail most, which services have the highest downtime, how one failure cascades to others, and what the financial cost of downtime is. InfraInsight answers all of these questions from a single dashboard.

---

## 4. Where did you obtain the dataset?

I generated it synthetically using Python with NumPy and Pandas. The dataset is entirely fictional and created for educational purposes.

---

## 5. Why did you use synthetic data?

Real infrastructure monitoring data contains sensitive business information and is not publicly available. Synthetic data lets me control the data quality, inject realistic patterns like CPU spikes and memory leaks, and demonstrate data cleaning skills by intentionally introducing issues.

---

## 6. How did you clean the dataset?

I built a cleaning pipeline in `data_cleaning.py` that:
- Converts timestamps to a consistent format
- Removes duplicate records
- Caps invalid percentage values above 100
- Standardises categorical values like environment names
- Fills missing numeric values using per-server forward-fill then median
- Engineers new features like rolling averages and health scores

---

## 7. How did you handle missing values?

I filled missing values per server using forward-fill first, then the server-level median as a fallback. This preserves the time-series continuity of each server's data rather than using a global average.

---

## 8. How did you identify duplicate records?

I used `drop_duplicates` on the combination of `timestamp` and `server_id`. A monitoring record is a duplicate only if the same server has two entries at the exact same timestamp.

---

## 9. What is exploratory data analysis?

EDA is the process of summarising and visualising a dataset to understand its structure, distributions, relationships and anomalies before building models. In this project I calculated descriptive statistics, correlation matrices, hourly traffic patterns, service-wise performance and failure frequency heatmaps.

---

## 10. Why did you use Pandas?

Pandas is the standard Python library for tabular data manipulation. It provides DataFrames, groupby operations, time-series resampling and merge operations that are essential for this project.

---

## 11. Why did you use NumPy?

NumPy provides fast array operations, random number generation with a fixed seed for reproducibility, and mathematical functions used in feature engineering and anomaly detection.

---

## 12. What is correlation?

Correlation measures the strength and direction of the linear relationship between two variables. A value of +1 means perfect positive correlation, -1 means perfect negative correlation, and 0 means no linear relationship.

---

## 13. What is the difference between correlation and causation?

Correlation means two variables move together. Causation means one variable directly causes the other. In this project, high CPU usage is correlated with increased response time, but I cannot claim CPU causes failures without controlled experiments. I label all findings as associations, not causes.

---

## 14. What is an outlier?

An outlier is a data point that differs significantly from other observations. In infrastructure monitoring, a CPU spike to 99% is a genuine operational event, not a data error. I distinguish between invalid data (e.g., CPU = 150%) and genuine anomalies.

---

## 15. What is a Z-score?

A Z-score measures how many standard deviations a value is from the mean. A Z-score above 3 or below -3 is typically considered an outlier. I use Z-score as one of three anomaly detection methods.

---

## 16. What is the IQR method?

The Interquartile Range method flags values below Q1 − 1.5×IQR or above Q3 + 1.5×IQR as outliers. It is more robust than Z-score for skewed distributions because it uses medians rather than means.

---

## 17. What is Isolation Forest?

Isolation Forest is an unsupervised machine learning algorithm that detects anomalies by randomly partitioning features. Anomalous points are isolated in fewer splits and receive lower anomaly scores. It works well for multivariate anomaly detection without requiring labelled data.

---

## 18. Why did you choose Isolation Forest?

Infrastructure monitoring data has no labelled anomalies in practice. Isolation Forest is unsupervised, handles high-dimensional data well, is computationally efficient on large datasets, and is interpretable enough to explain in an interview.

---

## 19. How does anomaly detection work in your project?

I use three methods: Isolation Forest, Z-score and IQR. Each method independently flags records as anomalous. The ensemble method marks a record as an anomaly only when at least two of the three methods agree, reducing false positives.

---

## 20. How did you evaluate the model?

I used proxy labels — records where `server_status = DOWN` or `incident_status = OPEN/RESOLVED` — as approximate ground truth. I calculated precision, recall and F1-score. I clearly state these are proxy labels, not true anomaly ground truth.

---

## 21. What is data leakage?

Data leakage occurs when information from the future or from the target variable is used as a model input, making the model appear better than it actually is. I prevented leakage by training only on the first 70% of chronologically ordered data and fitting the scaler only on training data.

---

## 22. What is MTTR?

Mean Time To Recovery is the average time taken to restore a service after a failure. It is calculated as total recovery duration divided by the number of resolved incidents. Lower MTTR means faster incident response.

---

## 23. What is MTBF?

Mean Time Between Failures is the average time between consecutive failures for a system. It is calculated as total operating time divided by the number of failures. Higher MTBF means better reliability.

---

## 24. What is SLA?

A Service Level Agreement is a commitment between a service provider and a customer that defines the expected level of service, typically expressed as an availability percentage such as 99.9%. Breaching an SLA can result in financial penalties.

---

## 25. How did you calculate availability?

```
Availability = (Total Monitored Time - Downtime) / Total Monitored Time × 100
```
I used a 90-day observation window and merged overlapping incident intervals per server to avoid double-counting downtime.

---

## 26. What is service dependency?

A service dependency means one service requires another to function. In this project, `A → B` means A depends on B. If B fails, A may also fail. I modelled these relationships as a directed graph using NetworkX.

---

## 27. What is a cascading failure?

A cascading failure occurs when one service failure triggers failures in dependent services. For example, if MySQL Database fails, Payment Service, Inventory Service and User Management Service — which all depend on MySQL — may also fail.

---

## 28. What is blast radius?

Blast radius is the number of services potentially affected when a specific service fails. I calculate it by traversing the reverse dependency graph to find all upstream services that depend on the failed service.

---

## 29. How did you calculate server health?

I calculate a weighted score from 0 to 100 using eight factors: CPU, memory, disk, latency, packet loss, error rate, anomaly frequency and incident frequency. Each factor is normalised against a threshold and multiplied by a documented weight. The weights sum to 100%.

---

## 30. How did you calculate financial loss?

```
Estimated Loss = Downtime Minutes × Revenue per Minute × Service Revenue Weight
```
Each service has a documented revenue weight reflecting its business criticality. For example, Payment Service has a weight of 0.30 because it directly handles transactions. All figures are estimates from synthetic data.

---

## 31. What is a SQL JOIN?

A JOIN combines rows from two tables based on a related column. INNER JOIN returns only matching rows. LEFT JOIN returns all rows from the left table and matching rows from the right. I use both in the analysis queries.

---

## 32. What is a CTE?

A Common Table Expression is a named temporary result set defined with the `WITH` keyword. It makes complex queries more readable by breaking them into logical steps. I use CTEs for availability calculations and health tier classification.

---

## 33. What is a window function?

A window function performs a calculation across a set of rows related to the current row without collapsing them into a single output row. Examples include `ROW_NUMBER()`, `RANK()`, `LAG()` and rolling averages using `ROWS BETWEEN`.

---

## 34. What is the difference between RANK and DENSE_RANK?

`RANK()` skips numbers after ties — if two rows tie for rank 1, the next rank is 3. `DENSE_RANK()` does not skip — the next rank after a tie is always the next consecutive number. I use `DENSE_RANK` for risk ranking to avoid gaps.

---

## 35. How did you use SQL in this project?

I wrote 30 analytical queries covering availability, MTTR, MTBF, top failing servers, SLA violations, financial impact and dependency analysis. I also created SQL views for reusable summaries and used CTEs, window functions and CASE WHEN expressions.

---

## 36. Why did you choose Streamlit?

Streamlit lets you build interactive data dashboards entirely in Python without needing HTML, CSS or JavaScript. It is fast to develop, supports Plotly charts natively, and is widely used in data science portfolios.

---

## 37. What challenges did you address in this project?

- Distinguishing genuine infrastructure anomalies from data quality errors
- Avoiding double-counting overlapping downtime intervals
- Preventing data leakage in time-series anomaly detection
- Building a dependency graph that correctly identifies blast radius direction
- Handling zero-failure and zero-request edge cases in KPI calculations

---

## 38. What are the limitations of your project?

- The dataset is synthetic, so findings do not reflect real infrastructure behaviour
- Proxy labels used for model evaluation are not true anomaly ground truth
- The financial loss model uses simplified assumptions
- The dependency graph is static and does not reflect real-time service health
- No real-time data ingestion is implemented

---

## 39. How would you connect this to real production data?

I would replace the CSV data source with a time-series database like Prometheus or InfluxDB, use a message queue like Kafka for real-time ingestion, and schedule the pipeline with Apache Airflow. The analytics and dashboard code would remain largely unchanged.

---

## 40. How would you improve this project in the future?

- Add real-time monitoring with WebSocket updates
- Implement predictive failure detection using LSTM or Prophet
- Add automated alerting via email or Slack
- Connect to a real MySQL or PostgreSQL database
- Add user authentication to the dashboard
- Deploy on AWS using ECS or EC2 with a CI/CD pipeline
