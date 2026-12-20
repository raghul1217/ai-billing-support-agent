# Payment and Refund Policy

## Accepted Payment Methods
Payments are processed automatically on the invoice date via the customer's registered payment method (corporate card or ACH). Each payment attempt creates a `Payment` record linked to the `Invoice`.

## Failed and Overdue Payments
If a payment fails (`payment_status = failed`), the system retries up to 3 times over 7 days. Accounts with unresolved overdue invoices transition to `past_due` and may be `suspended` after 14 days.

## Refund Policy
- Duplicate charges caused by system errors are refunded 100% within 5 business days.
- Unused partial months on cancelled subscriptions are not automatically prorated unless required by law or covered by an Enterprise SLA credit.
- Promotional discounts cannot be applied retroactively to already-issued invoices unless approved in writing by Billing Operations.
