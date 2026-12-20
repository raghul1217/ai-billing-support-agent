# Invoice Generation Policy

## Monthly Invoice Structure
Invoices combine the fixed recurring subscription fee (`subscription_charge`) and any metered overage fees (`usage_charge`):
- `total_amount = subscription_charge + usage_charge`

## Why an Invoice May Be Higher
An invoice can be higher than the base monthly subscription price when the customer's total API calls in the billing period exceed the plan's included API call allowance. The itemized `usage_charge` reflects those additional calls.

## Invoice Statuses
- `paid`: Full payment has been received and settled.
- `pending`: Invoice has been generated and is awaiting payment processing.
- `unpaid`: Payment has not been received by the initial due date.
- `overdue`: Invoice remains unpaid past the grace period; account may enter `past_due` status.
- `failed`: Automatic payment attempt failed; customer must update payment method.
