# Usage-Based Billing Policy

## Metered API Calls
Every subscription includes a monthly quota of API calls (`included_api_calls`). Usage is tracked via metered `UsageRecord` events containing `api_calls`, `usage_date`, and a unique `event_reference`.

## Overage Calculation
If total monthly API calls exceed the plan's `included_api_calls`, overage charges apply:
- `overage_calls = max(0, total_api_calls - included_api_calls)`
- `usage_charge = overage_calls * additional_call_price`

All monetary calculations use exact `Decimal` arithmetic rounded to two decimal places (`ROUND_HALF_UP`).

## Duplicate Event Protection
To prevent double-billing, each usage event must include a unique `event_reference` per customer. Submitting a duplicate `event_reference` is rejected with HTTP `409 Conflict` and is not counted toward usage.

## Invalid Usage Events
Usage events with zero or negative `api_calls` or missing `event_reference` are rejected with HTTP `422 Unprocessable Entity`.
