from django.contrib.auth import get_user_model
from django.db import models
from django.utils import timezone

User = get_user_model()


class PublishedCreatedModel(models.Model):
    is_published = models.BooleanField(
        'Опубликовано',
        default=True,
        help_text='Снимите галочку, чтобы скрыть публикацию.'
    )
    created_at = models.DateTimeField('Добавлено', auto_now_add=True)

    class Meta:
        abstract = True


class Category(PublishedCreatedModel):
    title = models.CharField('Заголовок', max_length=256)
    description = models.TextField('Описание')
    slug = models.SlugField(
        'Идентификатор',
        unique=True,
        help_text='Идентификатор страницы для URL; разрешены символы '
                  'латиницы, цифры, дефис и подчёркивание.'
    )

    class Meta:
        verbose_name = 'категория'
        verbose_name_plural = 'Категории'

    def __str__(self):
        return self.title


class Location(PublishedCreatedModel):
    name = models.CharField('Название места', max_length=256)

    class Meta:
        verbose_name = 'местоположение'
        verbose_name_plural = 'Местоположения'

    def __str__(self):
        return self.name


class Post(PublishedCreatedModel):
    title = models.CharField('Заголовок', max_length=256)
    text = models.TextField('Текст')
    pub_date = models.DateTimeField(
        'Дата и время публикации',
        help_text='Если установить дату и время в будущем — '
                  'можно делать отложенные публикации.'
    )
    author = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='posts',
        verbose_name='Автор публикации'
    )
    location = models.ForeignKey(
        Location,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='posts',
        verbose_name='Местоположение'
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        related_name='posts',
        verbose_name='Категория'
    )
    image = models.ImageField(
        'Фото',
        upload_to='post_images',
        blank=True
    )
    edited_at = models.DateTimeField(
        'Изменено',
        null=True,
        blank=True,
        editable=False
    )

    class Meta:
        verbose_name = 'публикация'
        verbose_name_plural = 'Публикации'
        ordering = ('-pub_date',)

    def __str__(self):
        return self.title

    @property
    def is_hidden(self):
        return hasattr(self, 'hidden_mark')

    @property
    def is_public(self):
        return (
            self.is_published
            and not self.is_hidden
            and self.category is not None
            and self.category.is_published
            and self.pub_date <= timezone.now()
        )


class HiddenPost(models.Model):
    post = models.OneToOneField(
        Post,
        on_delete=models.CASCADE,
        related_name='hidden_mark',
        verbose_name='Публикация'
    )

    class Meta:
        verbose_name = 'скрытая автором публикация'
        verbose_name_plural = 'Скрытые автором публикации'

    def __str__(self):
        return f'Скрыта автором: {self.post_id}'


class Comment(models.Model):
    text = models.TextField('Текст комментария')
    post = models.ForeignKey(
        Post,
        on_delete=models.CASCADE,
        related_name='comments',
        verbose_name='Публикация'
    )
    author = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='comments',
        verbose_name='Автор комментария'
    )
    created_at = models.DateTimeField('Добавлено', auto_now_add=True)

    class Meta:
        verbose_name = 'комментарий'
        verbose_name_plural = 'Комментарии'
        ordering = ('created_at',)

    def __str__(self):
        return self.text[:30]


class CommentEdit(models.Model):
    comment = models.OneToOneField(
        Comment,
        on_delete=models.CASCADE,
        related_name='edit',
        verbose_name='Комментарий'
    )
    edited_at = models.DateTimeField('Изменено')

    class Meta:
        verbose_name = 'правка комментария'
        verbose_name_plural = 'Правки комментариев'

    def __str__(self):
        return f'Правка комментария {self.comment_id}'


class HiddenComment(models.Model):
    comment = models.OneToOneField(
        Comment,
        on_delete=models.CASCADE,
        related_name='hidden_mark',
        verbose_name='Комментарий'
    )

    class Meta:
        verbose_name = 'скрытый комментарий'
        verbose_name_plural = 'Скрытые комментарии'

    def __str__(self):
        return f'Скрыт комментарий {self.comment_id}'
