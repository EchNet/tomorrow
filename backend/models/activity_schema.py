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
    "properties": {
        "title": {
            "type": "string",
            "minLength": 1
        },
        "description": {
            "type": "string",
            "minLength": 40,
            "maxLength": 280,
            "description": "Action-oriented: what to do there (40–160 words)."
        },
        "where": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "name": {
                    "type": "string",
                    "minLength": 1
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
            },
            "required": ["name", "lat", "lng"]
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
                        "type": "string",
                        "minLength": 1
                    },
                    # OpenAI strict validator rejects format:"uri"; use a simple http(s) pattern.
                    "href": {
                        "type": "string",
                        "pattern": "^https?://.+"
                    }
                },
                "required": ["type", "title", "href"]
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
            },
            "required": ["temp_c", "wind_kph", "precip_mm", "cloud_pct", "humidity_pct"]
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
            },
            "required": ["temp_c", "wind_kph", "precip_mm", "cloud_pct", "humidity_pct"]
        },
        "weather_dependence": {
            "type": "number",
            "minimum": 0.0,
            "maximum": 1.0
        }
    },
    # With strict:true, every top-level property in "properties" should be listed here too.
    "required": [
        "title", "description", "where", "duration_min", "tags", "urls", "ideal_weather",
        "weather_sigma", "weather_dependence"
    ]
}
