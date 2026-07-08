from django import forms


class CouponApplyForm(forms.Form):
    code = forms.CharField(max_length=40, required=False)


class ManualPaymentForm(forms.Form):
    """Payment-proof form for the manual/offline gateway."""

    payment_number = forms.CharField(
        max_length=40, label="Your bKash/Nagad Number", required=True
    )
    transaction_id = forms.CharField(max_length=120, label="Transaction ID", required=True)
    screenshot = forms.ImageField(label="Payment Screenshot", required=False)
