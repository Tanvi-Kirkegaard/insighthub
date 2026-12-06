from django.contrib import messages
from django.contrib.auth.mixins import (
    LoginRequiredMixin,
    PermissionRequiredMixin,
)
from django.db.models import ProtectedError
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
    """Display the topics in the catalogue as a list."""

    model = Topic
    template_name = "catalogue/topic_list.html"
    context_object_name = "topics"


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