from django.contrib import messages
from django.contrib.auth.mixins import (
    LoginRequiredMixin,
    PermissionRequiredMixin,
)
from django.db.models import ProtectedError, Q
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic import (
    ListView,
    DetailView,
    CreateView,
    UpdateView,
    DeleteView,
)

from .models import Topic
from .forms import TopicForm


class TopicListView(ListView):
    """
    Display topics with keyword search and sorting.
    """

    model = Topic
    template_name = "catalogue/topic_list.html"
    context_object_name = "topics"

    def get_queryset(self):
        queryset = super().get_queryset()

        search_query = self.request.GET.get(
            "q", ""
        ).strip()

        sort = self.request.GET.get(
            "sort", "newest"
        )

        if search_query:
            queryset = queryset.filter(
                Q(title__icontains=search_query)
                | Q(description__icontains=search_query)
            )

        if sort == "oldest":
            queryset = queryset.order_by(
                "created_at", "pk"
            )
        else:
            queryset = queryset.order_by(
                "-created_at", "-pk"
            )

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        context["search_query"] = self.request.GET.get(
            "q", ""
        ).strip()

        sort = self.request.GET.get(
            "sort", "newest"
        )

        context["selected_sort"] = (
            sort if sort in ("newest", "oldest")
            else "newest"
        )

        return context


class TopicDetailView(DetailView):
    """Display the details of a single topic."""

    model = Topic
    template_name = "catalogue/topic_detail.html"
    context_object_name = "topic"


class TopicCreateView(
    LoginRequiredMixin,
    PermissionRequiredMixin,
    CreateView,
):
    form_class = TopicForm
    template_name = "catalogue/topic_form.html"
    success_url = reverse_lazy("catalogue:topic-list")
    permission_required = "catalogue.add_topic"


class TopicUpdateView(
    LoginRequiredMixin,
    PermissionRequiredMixin,
    UpdateView,
):
    model = Topic
    form_class = TopicForm
    template_name = "catalogue/topic_form.html"
    success_url = reverse_lazy("catalogue:topic-list")
    permission_required = "catalogue.change_topic"


class TopicDeleteView(
    LoginRequiredMixin,
    PermissionRequiredMixin,
    DeleteView,
):
    model = Topic
    template_name = "catalogue/topic_confirm_delete.html"
    success_url = reverse_lazy("catalogue:topic-list")
    permission_required = "catalogue.delete_topic"

    def form_valid(self, form):
        try:
            return super().form_valid(form)
        except ProtectedError:
            messages.error(
                self.request,
                "This topic cannot be deleted because it has related surveys.",
            )

            return redirect(
                "catalogue:topic-detail",
                pk=self.object.pk,
            )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["dependent_surveys"] = self.object.surveys.all()
        return context