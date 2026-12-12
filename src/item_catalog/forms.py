from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField
from wtforms.validators import DataRequired, Length


class CategoryForm(FlaskForm):  # type: ignore[misc]
    name = StringField(
        "Name",
        validators=[DataRequired(), Length(max=80)],
        render_kw={"placeholder": "e.g. Camping, Board Games, Baking"},
    )


class ItemForm(FlaskForm):  # type: ignore[misc]
    name = StringField(
        "Name",
        validators=[DataRequired(), Length(max=80)],
        render_kw={"placeholder": "Enter the item's name"},
    )
    description = TextAreaField(
        "Description",
        validators=[Length(max=500)],
        render_kw={"placeholder": "What is it, and why does it belong here? (optional)"},
    )


class ConfirmForm(FlaskForm):  # type: ignore[misc]
    """No fields: exists so delete/logout/demo POSTs carry a CSRF token."""
