from enum import Enum


class UrlType(str, Enum):
  MAP = "map"
  SAFETY = "safety"
  TICKETS = "tickets"
  INFO = "info"
  FOOD = "food"
  PARKING = "parking"
  RULES = "rules"
  TRAIL = "trail"
