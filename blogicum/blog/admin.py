from django.contrib import admin
from django.utils.html import format_html
from django.utils.text import Truncator

from .models import Category, Comment, Location, Post
from .views import POSTS_PER_PAGE

TEXT_STYLE = (
    'display: -webkit-box; -webkit-box-orient: vertical; '
    '-webkit-line-clamp: 3; overflow: hidden; width: 22em;'
)


def shorten(text, length=200):
    return format_html(
        '<div style="{}">{}</div>',
        TEXT_STYLE,
        Truncator(text).chars(length)
    )


class PaginatedAdmin(admin.ModelAdmin):
    list_per_page = POSTS_PER_PAGE
    delete_text = 'Удалить выбранные'

    def get_actions(self, request):
        actions = super().get_actions(request)
        if 'delete_selected' in actions:
            func, name, _ = actions['delete_selected']
            actions['delete_selected'] = (func, name, self.delete_text)
        return actions


class PublishActionsMixin:
    actions = ('publish', 'unpublish')

    @admin.action(description='Опубликовать')
    def publish(self, request, queryset):
        queryset.update(is_published=True)

    @admin.action(description='Снять с публикации')
    def unpublish(self, request, queryset):
        queryset.update(is_published=False)


@admin.register(Category)
class CategoryAdmin(PublishActionsMixin, PaginatedAdmin):
    delete_text = 'Удалить выбранные категории'
    list_display = (
        'title', 'short_description', 'slug', 'is_published', 'created_at'
    )
    list_filter = ('is_published',)
    search_fields = ('title', 'description')

    @admin.display(description='Описание')
    def short_description(self, obj):
        return shorten(obj.description)


@admin.register(Location)
class LocationAdmin(PublishActionsMixin, PaginatedAdmin):
    delete_text = 'Удалить выбранные местоположения'
    list_display = ('name', 'is_published', 'created_at')
    list_filter = ('is_published',)
    search_fields = ('name',)


@admin.register(Post)
class PostAdmin(PublishActionsMixin, PaginatedAdmin):
    delete_text = 'Удалить выбранные публикации'
    list_display = (
        'title', 'short_text', 'author', 'category', 'pub_date',
        'is_published', 'hidden_by_author'
    )
    list_editable = ('is_published',)
    list_filter = ('is_published', 'category', 'pub_date')
    search_fields = ('title', 'text')
    date_hierarchy = 'pub_date'

    @admin.display(description='Текст')
    def short_text(self, obj):
        return shorten(obj.text)

    @admin.display(boolean=True, description='Скрыт автором')
    def hidden_by_author(self, obj):
        return obj.is_hidden


@admin.register(Comment)
class CommentAdmin(PaginatedAdmin):
    delete_text = 'Удалить выбранные комментарии'
    list_display = ('short_text', 'post', 'author', 'created_at')
    search_fields = ('text',)

    @admin.display(description='Текст')
    def short_text(self, obj):
        return shorten(obj.text)
