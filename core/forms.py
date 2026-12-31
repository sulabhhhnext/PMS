from django import forms


def date_widget(**attrs):
    """<input type="date"> that pre-fills correctly when editing."""
    return forms.DateInput(attrs={'type': 'date', **attrs}, format='%Y-%m-%d')


def time_widget(**attrs):
    """<input type="time"> that pre-fills correctly when editing."""
    return forms.TimeInput(attrs={'type': 'time', **attrs}, format='%H:%M')


class BootstrapFormMixin:
    """
    Adds Bootstrap 5 CSS classes to every field of a form, and marks fields
    that failed validation with `is-invalid` (which turns the border red).

    Use it as the FIRST base class:   class MyForm(BootstrapFormMixin, forms.ModelForm)
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput):
                css = 'form-check-input'
            elif isinstance(widget, forms.Select):
                css = 'form-select'
            else:
                css = 'form-control'
            widget.attrs['class'] = f"{widget.attrs.get('class', '')} {css}".strip()

    def full_clean(self):
        super().full_clean()
        for name in self._errors:
            if name in self.fields:
                widget = self.fields[name].widget
                widget.attrs['class'] = f"{widget.attrs.get('class', '')} is-invalid".strip()
