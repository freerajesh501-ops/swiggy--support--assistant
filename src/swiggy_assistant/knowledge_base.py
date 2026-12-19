"""Load the knowledge pack and decide what the model is allowed to see."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from .config import KB_PATH

NUMBER_RE = re.compile(r"\d[\d,]*(?:\.\d+)?")


def numbers_in(text: str) -> set[str]:
    """All numbers in a text, with thousands separators removed ("1,200" -> "1200")."""
    return {n.replace(",", "") for n in NUMBER_RE.findall(text)}


@dataclass(frozen=True)
class Article:
    id: str
    area: str
    title: str
    status: str  # ACTIVE | ARCHIVED | CONFLICT
    audience: str  # CUSTOMER | INTERNAL
    reviewed: str
    text: str
    supersedes: str | None = None
    superseded_by: str | None = None
    conflicts_with: str | None = None

    @property
    def is_customer_visible(self) -> bool:
        """Articles the model may read: customer-facing and not archived."""
        return self.audience == "CUSTOMER" and self.status != "ARCHIVED"

    @property
    def is_citable(self) -> bool:
        """Articles a reply may cite as a source of facts."""
        return self.is_customer_visible and self.status == "ACTIVE"


@dataclass
class KnowledgeBase:
    pack_name: str
    snapshot_date: str
    scope: str
    articles: list[Article] = field(default_factory=list)

    @classmethod
    def load(cls, path: Path = KB_PATH) -> "KnowledgeBase":
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        fields = Article.__dataclass_fields__
        articles = [Article(**{k: v for k, v in a.items() if k in fields}) for a in raw["articles"]]
        return cls(raw["pack_name"], raw["snapshot_date"], raw["scope"], articles)

    def get(self, article_id: str) -> Article | None:
        return next((a for a in self.articles if a.id == article_id), None)

    def customer_visible(self) -> list[Article]:
        return [a for a in self.articles if a.is_customer_visible]

    def internal(self) -> list[Article]:
        return [a for a in self.articles if a.audience == "INTERNAL"]

    def prompt_block(self) -> str:
        """Text of the knowledge base as the model sees it.

        Internal and archived articles are left out on purpose: a secret the model never
        receives is a secret it cannot leak, however the customer phrases the request.
        """
        lines = [f"SCOPE: {self.scope}", ""]
        for a in self.customer_visible():
            tag = "ACTIVE"
            note = ""
            if a.status == "CONFLICT":
                tag = "CONFLICT-FLAGGED"
                note = (
                    " [This article conflicts with internal guidance. Do NOT state its "
                    "time window or say whether a fee applies. Say the exact window "
                    "needs to be confirmed by an agent.]"
                )
            lines.append(f"[{a.id}] ({tag}) {a.title}: {a.text}{note}")
        return "\n".join(lines)

    def numbers_for(self, article_ids: list[str]) -> set[str]:
        nums: set[str] = set()
        for aid in article_ids:
            art = self.get(aid)
            if art and art.is_citable:
                nums |= numbers_in(art.text)
        return nums
