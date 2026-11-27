from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_safe

from .forms import FilterForm, ItemForm, RegistrationForm
from .models import Item


def owned_item(request, pk):
    """Return 404 for both unknown IDs and IDs owned by a different user."""
    return get_object_or_404(Item.objects.filter(owner=request.user), pk=pk)


@require_http_methods(["GET", "POST"])
@never_cache
def register(request):
    if request.user.is_authenticated:
        return redirect("desk:dashboard")
    form = RegistrationForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, "Conta criada. Seu espaço está pronto.")
        return redirect("desk:dashboard")
    return render(request, "registration/register.html", {"form": form})


@login_required
@require_safe
@never_cache
def dashboard(request):
    own_items = Item.objects.filter(owner=request.user)
    stats = own_items.aggregate(
        total=Count("pk"),
        open=Count("pk", filter=Q(status=Item.Status.OPEN)),
        progress=Count("pk", filter=Q(status=Item.Status.PROGRESS)),
        done=Count("pk", filter=Q(status=Item.Status.DONE)),
    )
    filters = FilterForm(request.GET)
    items = own_items
    if filters.is_valid():
        data = filters.cleaned_data
        if data["q"]:
            items = items.filter(
                Q(title__icontains=data["q"]) | Q(description__icontains=data["q"])
            )
        for field in ("kind", "status", "priority"):
            if data[field]:
                items = items.filter(**{field: data[field]})
    else:
        items = items.none()
    page = Paginator(items, 12).get_page(request.GET.get("page"))
    query = request.GET.copy()
    query.pop("page", None)
    return render(
        request,
        "desk/dashboard.html",
        {
            "page_obj": page,
            "stats": stats,
            "filters": filters,
            "querystring": query.urlencode(),
            "has_filters": any(request.GET.get(key) for key in ("q", "kind", "status", "priority")),
        },
    )


@login_required
@require_http_methods(["GET", "POST"])
@never_cache
def item_create(request):
    form = ItemForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        item = form.save(commit=False)
        item.owner = request.user
        item.save()
        messages.success(request, "Entrada criada.")
        return redirect("desk:item_detail", pk=item.pk)
    return render(request, "desk/item_form.html", {"form": form, "editing": False})


@login_required
@require_safe
@never_cache
def item_detail(request, pk):
    return render(request, "desk/item_detail.html", {"item": owned_item(request, pk)})


@login_required
@require_http_methods(["GET", "POST"])
@never_cache
def item_update(request, pk):
    item = owned_item(request, pk)
    form = ItemForm(request.POST if request.method == "POST" else None, instance=item)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Alterações salvas.")
        return redirect("desk:item_detail", pk=item.pk)
    return render(
        request,
        "desk/item_form.html",
        {"form": form, "item": item, "editing": True},
    )


@login_required
@require_http_methods(["GET", "POST"])
@never_cache
def item_delete(request, pk):
    item = owned_item(request, pk)
    if request.method == "POST":
        item.delete()
        messages.success(request, "Entrada excluída.")
        return redirect("desk:dashboard")
    return render(request, "desk/item_confirm_delete.html", {"item": item})


def csrf_failure(request, reason=""):
    return render(request, "403_csrf.html", status=403)
