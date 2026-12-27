"""Calculations for the dashboard."""

class DashboardAnalytics:
    def __init__(self, data):
        self.data = data

    def summary(self, column):
        values = self.data[column].dropna()
        return {
            "average": values.mean(),
            "highest": values.max(),
            "above_average": int((values > values.mean()).sum()),
        }

    def group_average(self, category, column):
        return self.data.groupby(category)[column].mean()

class CountryComparison:
    def __init__(self, data):
        self.data = data

    def compare(self):
        countries = self.data[self.data["population"] > 0].copy()  # Avoid dividing by zero
        countries["cases_per_100k"] = countries["cases"] / countries["population"] * 100000
        return countries.sort_values("cases_per_100k", ascending=False)[["country", "cases_per_100k"]]
