import redis
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import EmptyPage, PageNotAnInteger, Paginator
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from actions.utils import create_action

from .forms import ImageCreateForm
from .models import Image


redis_client = redis.Redis(
    host=settings.REDIS_HOST,
    port=settings.REDIS_PORT,
    db=settings.REDIS_DB,
    socket_connect_timeout=1,
    socket_timeout=1,
)


@login_required
def image_create(request):
    if request.method == "POST":
        form = ImageCreateForm(data=request.POST)
        if form.is_valid():
            new_image = form.save(commit=False)
            new_image.user = request.user
            new_image.save()
            create_action(request.user, "bookmarked image", new_image)
            messages.success(request, "Imagem adicionada com sucesso.")
            return redirect(new_image.get_absolute_url())
    else:
        form = ImageCreateForm(data=request.GET)

    return render(
        request,
        "images/image/create.html",
        {"section": "images", "form": form},
    )


def image_detail(request, id, slug):
    image = get_object_or_404(Image, id=id, slug=slug)
    try:
        total_views = redis_client.incr(f"image:{image.id}:views")
        redis_client.zincrby("image_ranking", 1, image.id)
    except redis.RedisError:
        total_views = 0

    return render(
        request,
        "images/image/detail.html",
        {
            "section": "images",
            "image": image,
            "total_views": total_views,
        },
    )


@login_required
@require_POST
def image_like(request):
    image_id = request.POST.get("id")
    action = request.POST.get("action")

    if action not in {"like", "unlike"} or not image_id:
        return JsonResponse({"status": "error"}, status=400)

    image = get_object_or_404(Image, id=image_id)
    if action == "like":
        if not image.users_like.filter(pk=request.user.pk).exists():
            image.users_like.add(request.user)
            create_action(request.user, "likes", image)
    else:
        image.users_like.remove(request.user)

    return JsonResponse({"status": "ok"})


@login_required
def image_list(request):
    paginator = Paginator(Image.objects.all(), 8)
    page = request.GET.get("page")
    images_only = request.GET.get("images_only")

    try:
        images = paginator.page(page)
    except PageNotAnInteger:
        images = paginator.page(1)
    except EmptyPage:
        if images_only:
            return HttpResponse("")
        images = paginator.page(paginator.num_pages)

    template = (
        "images/image/list_images.html"
        if images_only
        else "images/image/list.html"
    )
    return render(
        request,
        template,
        {"section": "images", "images": images},
    )


@login_required
def image_ranking(request):
    try:
        ranking_ids = redis_client.zrevrange("image_ranking", 0, 9)
    except redis.RedisError:
        ranking_ids = []

    image_ids = []
    for value in ranking_ids:
        try:
            image_ids.append(int(value))
        except (TypeError, ValueError):
            continue

    images_by_id = {
        image.id: image
        for image in Image.objects.filter(id__in=image_ids)
    }
    most_viewed = [
        images_by_id[image_id]
        for image_id in image_ids
        if image_id in images_by_id
    ]

    return render(
        request,
        "images/image/ranking.html",
        {"section": "images", "most_viewed": most_viewed},
    )
