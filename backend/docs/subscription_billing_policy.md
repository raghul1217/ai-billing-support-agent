# Subscription Billing Policy

## Overview
All SaaS subscriptions are billed on a recurring monthly cycle starting from the subscription `start_date`. Each customer is assigned to one active plan with a fixed monthly base fee and an included monthly API call allowance.

## Available Plans
- **Starter Core**: \$49.00/month, includes 10,000 API calls per month. Additional API calls are billed at \$0.0100 per call.
- **Growth Pro**: \$199.00/month, includes 50,000 API calls per month. Additional API calls are billed at \$0.0050 per call.
- **Enterprise Scale**: \$499.00/month, includes 200,000 API calls per month. Additional API calls are billed at \$0.0025 per call.

## Plan Changes and Upgrades
Upgrades take effect immediately, and the new monthly allowance applies to the current billing cycle. Downgrades take effect at the start of the next billing cycle.

## Subscription Expiration
When a subscription reaches its `end_date` without renewal, its status transitions to `expired`. Expired subscriptions cannot process new metered API calls, and access to API endpoints is suspended until the subscription is renewed and any outstanding balance is settled.
