from fastapi import FastAPI
from pydantic import BaseModel, Field
from matcher import recommend

app = FastAPI(title="Study First - AI Post Recommender")


class RecommendRequest(BaseModel):
    tutor: dict                                   # username, favoriteSubjects, description (NO password)
    posts: list[dict]                             # open HelpPosts
    history: list[dict] = Field(default_factory=list)       # tutor's completed sessions
    tutee_ratings: dict[str, float] = Field(default_factory=dict)  # username(lowercase) -> avg stars
    top_k: int = 10


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/recommend")
def recommend_posts(req: RecommendRequest):
    return recommend(req.tutor, req.posts, req.history, req.tutee_ratings, req.top_k)
