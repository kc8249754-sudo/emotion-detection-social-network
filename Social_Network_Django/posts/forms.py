from django import forms
from django.conf import settings
from django.core.exceptions import ValidationError


class PostForm(forms.Form):
    post_content = forms.CharField(strip=True, max_length=settings.MAX_POST_LENGTH,
                                   error_messages={"required": "Write something before posting."})
    image = forms.ImageField(required=False)

    def clean_image(self):
        f = self.cleaned_data.get("image")
        if f and f.size > settings.MAX_IMAGE_BYTES:
            raise ValidationError("Image must be smaller than 5 MB.")
        return f


class CommentForm(forms.Form):
    comment_text = forms.CharField(strip=True, max_length=settings.MAX_COMMENT_LENGTH,
                                   error_messages={"required": "Write a comment first."})
