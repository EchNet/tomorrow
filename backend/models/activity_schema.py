ACTIVITY_JSON_SCHEMA = {
    "$schema":
    "https://json-schema.org/draft/2020-12/schema",
    "$id":
    "https://yourapp.example/schemas/activity.json",
    "title":
    "Activity",
    "type":
    "object",
    "additionalProperties":
    False,
    "required": [
        "title", "description", "where", "tags", "urls", "ideal_weather", "weather_sigma",
        "weather_dependence"
    ],
    "properties": {
        "title": {
            "type": "string",
            "minLength": 1
        },
        "description": {
            "type": "string",
            "minLength": 40,
            "maxLength": 280,
            "description":
            "Brief, action-oriented guidance: what to do there, how to experience it."
        },
        "where": {
            "type": "object",
            "required": ["name", "lat", "lng"],
            "additionalProperties": False,
            "properties": {
                "name": {
                    "type": "string"
                },
                "lat": {
                    "type": "number",
                    "minimum": -90,
                    "maximum": 90
                },
                "lng": {
                    "type": "number",
                    "minimum": -180,
                    "maximum": 180
                }
            }
        },
        "duration_min": {
            "type": "integer",
            "minimum": 15,
            "maximum": 1440
        },
        "tags": {
            "type": "array",
            "items": {
                "type": "string"
            },
            "minItems": 1
        },
        "urls": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["type", "href"],
                "additionalProperties": False,
                "properties": {
                    "type": {
                        "type":
                        "string",
                        "enum": [
                            "map", "safety", "tickets", "info", "food", "parking", "rules",
                            "trail", "website"
                        ]
                    },
                    "title": {
                        "type": "string"
                    },
                    "href": {
                        "type": "string",
                        "format": "uri"
                    }
                }
            }
        },
        "ideal_weather": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "temp_c": {
                    "type": "number"
                },
                "wind_kph": {
                    "type": "number"
                },
                "precip_mm": {
                    "type": "number"
                },
                "cloud_pct": {
                    "type": "number"
                },
                "humidity_pct": {
                    "type": "number"
                }
            }
        },
        "weather_sigma": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "temp_c": {
                    "type": "number"
                },
                "wind_kph": {
                    "type": "number"
                },
                "precip_mm": {
                    "type": "number"
                },
                "cloud_pct": {
                    "type": "number"
                },
                "humidity_pct": {
                    "type": "number"
                }
            }
        },
        "weather_dependence": {
            "type": "number",
            "minimum": 0.0,
            "maximum": 1.0
        }
    }
}
