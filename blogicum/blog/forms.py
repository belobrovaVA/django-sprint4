from django import forms
from django.contrib.auth import get_user_model
from django.utils import timezone

from .models import Comment, Post

User = get_user_model()


class PostForm(forms.ModelForm):
    is_delayed = forms.BooleanField(
        label='Отложенная публикация',
        required=False,
        help_text=(
            'Отметьте, чтобы пост появился на сайте в выбранные '
            'дату и время (они должны быть в будущем).'
        )
    )

    field_order = (
        'title', 'text', 'pub_date', 'is_delayed', 'location',
        'category', 'is_published', 'image'
    )

    class Meta:
        model = Post
        fields = (
            'title', 'text', 'pub_date', 'location', 'category',
            'is_published', 'image'
        )
        widgets = {
            'pub_date': forms.DateTimeInput(
                format='%Y-%m-%dT%H:%M',
                attrs={'type': 'datetime-local'}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['pub_date'].initial = timezone.now
        pub_date = self.instance.pub_date
        if pub_date and pub_date > timezone.now():
            self.fields['is_delayed'].initial = True

    def clean(self):
        cleaned_data = super().clean()
        pub_date = cleaned_data.get('pub_date')
        if pub_date is None:
            return cleaned_data
        is_future = pub_date > timezone.now()
        if cleaned_data.get('is_delayed') and not is_future:
            self.add_error(
                'pub_date',
                'Для отложенной публикации выберите дату и время '
                'в будущем.'
            )
        elif is_future and not cleaned_data.get('is_delayed'):
            self.add_error(
                'is_delayed',
                'Дата в будущем: отметьте «Отложенная публикация» '
                'или выберите текущее время.'
            )
        return cleaned_data


class UserForm(forms.ModelForm):

    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'username', 'email')


class CommentForm(forms.ModelForm):

    class Meta:
        model = Comment
        fields = ('text',)
        widgets = {
            'text': forms.Textarea(attrs={'rows': 3}),
        }
