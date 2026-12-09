
# Executive Analytics Capstone 

## Project Overview
This project turns customer churn analysis into an executive-level
decision presentation. It summarizes five business insights, provides
retention recommendations, and calculates an illustrative impact scenario.

## Business Objective
Identify customer groups that may need retention support and propose
actions that can be evaluated through a controlled pilot.

## Five Insights
1. Overall customer churn rate
2. Churn rate by contract type
3. Churn rate by customer tenure
4. Churn rate by monthly-charge group
5. Churn and customer distribution by rule-based risk segment

## Tools
- Python
- Pandas
- Streamlit
- Plotly
- python-pptx

## Run Locally
Install the dependencies:

    py -m pip install -r requirements.txt

Run the application:

    py -m streamlit run app.py

Upload customer_churn_sample.csv in the sidebar if required.

## Risk Scoring
The transparent rule-based score uses available fields such as tenure,
contract, monthly charges, payment method, technical support, and online
security. Scores are grouped into Low, Medium, and High risk.

The score is not a trained machine-learning prediction and is not a
calibrated probability of churn.

## Impact Assumptions
The presentation shows an illustrative scenario where 5%–10% of observed
churners are retained for an additional three months at the median monthly
charge. The scenario excludes discounts, costs, taxes, and profit margin.

These values are assumptions, not measured or guaranteed business results.

## Limitations
- Historical patterns do not prove causation.
- The sample may not represent the complete customer population.
- Missing columns can limit some comparisons.
- Business impact must be verified through a retention pilot.
- Customer privacy and dataset-sharing permissions must be respected.

## Recommended Next Steps
Validate the findings, run a small retention experiment, compare the
results against a control group, and measure net financial benefit before
expanding the intervention.
