from django.contrib import admin
from django.utils import timezone

from .models import Category, Comment, Location, Post


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    pass


@admin.register(Location)
class LocationAdmin(admin.ModelAdmin):
    pass


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = (
        'title', 'author', 'category', 'pub_date', 'is_published',
        'is_scheduled',
    )
    list_editable = ('is_published',)
    list_filter = ('is_published', 'category', 'pub_date')
    search_fields = ('title', 'text')
    date_hierarchy = 'pub_date'
    actions = ('publish_now', 'publish_posts', 'unpublish_posts')

    @admin.display(boolean=True, description='Отложен')
    def is_scheduled(self, obj):
        return obj.pub_date > timezone.now()

    @admin.action(description='Опубликовать сейчас (дата = сейчас)')
    def publish_now(self, request, queryset):
        queryset.update(pub_date=timezone.now(), is_published=True)

    @admin.action(description='Отметить как опубликованные')
    def publish_posts(self, request, queryset):
        queryset.update(is_published=True)

    @admin.action(description='Снять с публикации')
    def unpublish_posts(self, request, queryset):
        queryset.update(is_published=False)


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    pass
