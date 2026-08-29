from pydantic import BaseModel


class HistoryStats(BaseModel):
    applications: int
    average_score: int
    responses: int
    interviews: int


class HistoryInsight(BaseModel):
    lowest_dimension: str | None
    average: float | None
    detail: str


class HistoryOverview(BaseModel):
    stats: HistoryStats
    insight: HistoryInsight
