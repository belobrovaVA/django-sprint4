from django import forms
from django.contrib.auth import get_user_model
from django.utils import timezone

from .models import Comment, HiddenPost, Post

User = get_user_model()


class PostForm(forms.ModelForm):
    publish = forms.BooleanField(
        label='Опубликовано',
        required=False,
        initial=True,
        help_text='Снимите галочку, чтобы скрыть публикацию.'
    )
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
        'category', 'publish', 'image'
    )

    class Meta:
        model = Post
        fields = (
            'title', 'text', 'pub_date', 'location', 'category', 'image'
        )
        widgets = {
            'pub_date': forms.DateTimeInput(
                format='%Y-%m-%dT%H:%M',
                attrs={'type': 'datetime-local'}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['pub_date'].required = False
        self.fields['pub_date'].initial = timezone.now
        if self.instance.pk:
            self.fields['publish'].initial = not self.instance.is_hidden
            if self.instance.pub_date > timezone.now():
                self.fields['is_delayed'].initial = True

    def _date_unchanged(self, pub_date):
        old = self.instance.pub_date
        if not self.instance.pk or old is None:
            return False
        return (
            old.replace(second=0, microsecond=0)
            == pub_date.replace(second=0, microsecond=0)
        )

    def clean(self):
        cleaned_data = super().clean()
        if 'pub_date' in self.errors:
            return cleaned_data
        now = timezone.now()
        pub_date = cleaned_data.get('pub_date')
        if pub_date is None:
            pub_date = now
            cleaned_data['pub_date'] = pub_date
        if not self._date_unchanged(pub_date):
            today = timezone.localtime(now).replace(
                hour=0, minute=0, second=0, microsecond=0
            )
            if pub_date < today:
                self.add_error(
                    'pub_date',
                    'Нельзя публиковать пост с датой в прошлом. '
                    'Выберите сегодняшнюю дату или дату в будущем.'
                )
                return cleaned_data
        is_future = pub_date > now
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

    def set_hidden(self, post):
        if self.cleaned_data['publish']:
            HiddenPost.objects.filter(post=post).delete()
        else:
            HiddenPost.objects.get_or_create(post=post)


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
