from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, IntegerField, OuterRef, Subquery
from django.db.models.functions import Coalesce
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import CommentForm, PostForm, UserForm
from .models import Category, Comment, CommentEdit, Post

User = get_user_model()

POSTS_PER_PAGE = 10


def get_posts(posts=Post.objects, published_only=True):
    posts = posts.select_related('author', 'location', 'category')
    if published_only:
        posts = posts.filter(
            is_published=True,
            category__is_published=True,
            pub_date__lte=timezone.now(),
            hidden_mark__isnull=True
        )
    visible_comments = Comment.objects.filter(
        post=OuterRef('pk'),
        hidden_mark__isnull=True
    ).order_by().values('post').annotate(
        total=Count('pk')
    ).values('total')
    return posts.annotate(
        comment_count=Coalesce(
            Subquery(visible_comments),
            0,
            output_field=IntegerField()
        )
    ).order_by(*Post._meta.ordering)


def paginate(request, posts):
    paginator = Paginator(posts, POSTS_PER_PAGE)
    return paginator.get_page(request.GET.get('page'))


def index(request):
    page_obj = paginate(request, get_posts())
    return render(request, 'blog/index.html', {'page_obj': page_obj})


def post_detail(request, post_id):
    post = get_object_or_404(Post, pk=post_id)
    can_see_all = (
        request.user == post.author or request.user.is_superuser
    )
    if not can_see_all:
        post = get_object_or_404(get_posts(), pk=post_id)
    return render(
        request,
        'blog/detail.html',
        {
            'post': post,
            'form': CommentForm(),
            'comments': post.comments.filter(
                hidden_mark__isnull=True
            ).select_related('author', 'edit'),
            'can_comment': post.is_public,
        }
    )


def category_posts(request, category_slug):
    category = get_object_or_404(
        Category,
        slug=category_slug,
        is_published=True
    )
    page_obj = paginate(request, get_posts(category.posts))
    return render(
        request,
        'blog/category.html',
        {'category': category, 'page_obj': page_obj}
    )


def profile(request, username):
    user_profile = get_object_or_404(User, username=username)
    see_all = request.user == user_profile or request.user.is_superuser
    posts = get_posts(user_profile.posts, published_only=not see_all)
    return render(
        request,
        'blog/profile.html',
        {'profile': user_profile, 'page_obj': paginate(request, posts)}
    )


@login_required
def edit_profile(request):
    form = UserForm(request.POST or None, instance=request.user)
    if form.is_valid():
        form.save()
        return redirect('blog:profile', username=request.user.username)
    return render(request, 'blog/user.html', {'form': form})


@login_required
def create_post(request):
    form = PostForm(request.POST or None, request.FILES or None)
    if form.is_valid():
        post = form.save(commit=False)
        post.author = request.user
        post.save()
        form.set_hidden(post)
        return redirect('blog:profile', username=request.user.username)
    return render(request, 'blog/create.html', {'form': form})


def edit_post(request, post_id):
    post = get_object_or_404(Post, pk=post_id)
    if post.author != request.user:
        return redirect('blog:post_detail', post_id=post_id)
    form = PostForm(
        request.POST or None,
        request.FILES or None,
        instance=post
    )
    if form.is_valid():
        post = form.save(commit=False)
        post.edited_at = timezone.now()
        post.save()
        form.set_hidden(post)
        return redirect('blog:post_detail', post_id=post_id)
    return render(request, 'blog/create.html', {'form': form})


def delete_post(request, post_id):
    post = get_object_or_404(Post, pk=post_id)
    if post.author != request.user:
        return redirect('blog:post_detail', post_id=post_id)
    if request.method == 'POST':
        post.delete()
        return redirect('blog:profile', username=request.user.username)
    return render(
        request,
        'blog/create.html',
        {'form': PostForm(instance=post), 'post': post}
    )


@login_required
def add_comment(request, post_id):
    post = get_object_or_404(get_posts(), pk=post_id)
    form = CommentForm(request.POST)
    if form.is_valid():
        comment = form.save(commit=False)
        comment.author = request.user
        comment.post = post
        comment.save()
    return redirect('blog:post_detail', post_id=post_id)


@login_required
def edit_comment(request, post_id, comment_id):
    comment = get_object_or_404(
        Comment,
        pk=comment_id,
        post_id=post_id,
        author=request.user
    )
    form = CommentForm(request.POST or None, instance=comment)
    if form.is_valid():
        form.save()
        CommentEdit.objects.update_or_create(
            comment=comment,
            defaults={'edited_at': timezone.now()}
        )
        return redirect('blog:post_detail', post_id=post_id)
    return render(
        request,
        'blog/comment.html',
        {'form': form, 'comment': comment}
    )


@login_required
def delete_comment(request, post_id, comment_id):
    comment = get_object_or_404(
        Comment,
        pk=comment_id,
        post_id=post_id,
        author=request.user
    )
    if request.method == 'POST':
        comment.delete()
        return redirect('blog:post_detail', post_id=post_id)
    return render(request, 'blog/comment.html', {'comment': comment})
