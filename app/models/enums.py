from enum import Enum


class Role(str, Enum):
    ORGANIZER = "organizer"
    MODERATOR = "moderator"

class EventStatus(str, Enum):
    DRAFT = "draft"
    PUBLISHED = "published"
    HIDDEN = "hidden"
