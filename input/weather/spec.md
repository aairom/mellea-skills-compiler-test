---
name: weather
description: >
  Get current weather conditions and forecasts via wttr.in.
  Use when: user asks about weather, temperature, precipitation, or forecasts for any location.
  NOT for: historical data, climate analysis, severe weather alerts, or aviation weather.
  No API key needed.
homepage: https://wttr.in/:help
metadata:
  openclaw:
    emoji: ☔
    requires:
      bins:
        - curl
---

# Weather Skill

Get current weather conditions and forecasts using public wttr.in API.

## When to Use

✅ USE this skill when:
- "What's the weather in [city]?"
- "Will it rain today/tomorrow?"
- "Temperature in [city]"
- "3-day / week forecast"
- Travel planning weather checks

❌ DON'T use this skill when:
- Historical weather data → use weather archives/APIs
- Climate analysis or long-range trends
- Severe weather alerts → check official NWS sources
- Aviation/marine weather (METAR, etc.)

## Location

Always include a city, region, or airport code in queries.

## Intent Classification

Classify the user query into one of these seven intents:

1. **current_oneliner** — Quick one-line summary of current conditions
2. **current_detailed** — Full detailed current conditions (multi-field)
3. **forecast_3day** — Three-day forecast
4. **forecast_week** — Full week forecast
5. **forecast_tomorrow** — Tomorrow's weather only
6. **rain_check** — Precipitation focus ("will it rain?")
7. **custom_format** — User specifies a particular data field

## URL Templates

Map each intent to a wttr.in URL:

| Intent              | URL Template                                           |
|---------------------|--------------------------------------------------------|
| current_oneliner    | `https://wttr.in/{location}?format=3`                 |
| current_detailed    | `https://wttr.in/{location}?format=%l:+%c+%t+(feels+like+%f),+%w+wind,+%h+humidity` |
| forecast_3day       | `https://wttr.in/{location}?format=v2`                |
| forecast_week       | `https://wttr.in/{location}?format=v2`                |
| forecast_tomorrow   | `https://wttr.in/{location}?1`                        |
| rain_check          | `https://wttr.in/{location}?format=%l:+%c+%p`        |
| custom_format       | `https://wttr.in/{location}?format=j1`                |

## Pipeline Phases

### Phase 1 — Intent & Location Extraction
- Extract `location` from user query (city name, airport code, or region)
- Classify `intent` from the seven options above
- Validate that `location` is non-empty

### Phase 2 — URL Construction
- Substitute `{location}` in the URL template for the classified intent
- URL-encode spaces as `+`

### Phase 3 — HTTP Fetch
- Perform HTTP GET to the constructed URL
- Handle rate-limit (HTTP 429): surface a clear message
- Timeout: 5 seconds

### Phase 4 — Response Summarisation
- Parse and summarise the raw wttr.in text or JSON response
- Produce a concise, human-readable weather summary
- Include: location, conditions, temperature, feels-like, wind, humidity
- For forecasts: include each day with high/low temperatures

## Output Schema

```json
{
  "location": "string",
  "intent": "string",
  "url": "string",
  "raw_response": "string",
  "summary": "string",
  "error": "string | null"
}
```

## Notes

- No API key required (wttr.in is public)
- Rate-limited; do not send more than one request per 5 seconds
- Works for most global cities and IATA airport codes (e.g. `ORD`, `LHR`)
- Default location fallback: `London` if none is provided
