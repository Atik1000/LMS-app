"""Payments signals.

Approval-driven enrollment is handled explicitly in ``services.approve_payment``
(clearer control flow than a signal). This module is kept as an extension point
for future automated gateways (webhook-driven settlement, etc.).
"""
