from dataclasses import dataclass, field
from typing import List


@dataclass
class Section:
    title: str
    paragraphs: List[str] = field(default_factory=list)


@dataclass
class PageChunk:
    section_title: str
    lines: List[str] = field(default_factory=list)


@dataclass
class Document:
    title: str
    sections: List[Section] = field(default_factory=list)
    source_format: str = ""
