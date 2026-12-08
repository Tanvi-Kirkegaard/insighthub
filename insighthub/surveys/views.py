from django.db.models import Model, Q
from django.views.generic import ListView, CreateView, DetailView, UpdateView, DeleteView
from .mixins import SurveyOwnerOrManagerMixin, QuestionOwnerOrManagerMixin

from catalogue.models import Topic
from .models import Survey, Question, Choice
from .forms import SurveyForm, QuestionForm, ChoiceForm
from django.urls import reverse_lazy, reverse
from django.shortcuts import get_object_or_404
from django.contrib.auth.mixins import (LoginRequiredMixin, PermissionRequiredMixin)
from .mixins import SurveyOwnerOrManagerMixin
from django.utils import timezone


class SurveyListView(ListView):
    """
    Display surveys with keyword search,
    topic filtering and sorting.
    """

    model = Survey
    template_name = "surveys/survey_list.html"
    context_object_name = "surveys"

    def get_queryset(self):
        queryset = super().get_queryset()

        search_query = self.request.GET.get(
            "q", ""
        ).strip()

        topic = self.request.GET.get(
            "topic", ""
        )

        sort = self.request.GET.get(
            "sort", "newest"
        )

        if search_query:
            queryset = queryset.filter(
                Q(title__icontains=search_query)
                | Q(description__icontains=search_query)
                | Q(topic__title__icontains=search_query)
            )

        if topic:
            queryset = queryset.filter(
                topic_id=topic
            )

        if sort == "launch":
            queryset = queryset.order_by(
                "launch_date", "pk"
            )

        elif sort == "expiration":
            queryset = queryset.order_by(
                "expiration_date", "pk"
            )

        else:
            queryset = queryset.order_by(
                "-created_at", "-pk"
            )

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        context["topics"] = Topic.objects.all()

        context["search_query"] = self.request.GET.get(
            "q", ""
        ).strip()

        context["selected_topic"] = self.request.GET.get(
            "topic", ""
        )

        sort = self.request.GET.get(
            "sort", "newest"
        )

        context["selected_sort"] = (
            sort
            if sort in ("newest", "launch", "expiration")
            else "newest"
        )

        return context


class SurveyCreateView(
    LoginRequiredMixin,
    PermissionRequiredMixin,
    CreateView,
):
    model = Survey
    form_class = SurveyForm
    template_name = "surveys/survey_form.html"
    success_url = reverse_lazy("surveys:survey-list")
    permission_required = "surveys.add_survey"
    raise_exception = False

    def form_valid(self, form):
        form.instance.owner = self.request.user
        return super().form_valid(form)

class SurveyDetailView(DetailView):
    model = Survey
    template_name = 'surveys/survey_detail.html'
    context_object_name = 'survey'

class SurveyUpdateView(SurveyOwnerOrManagerMixin, UpdateView):
    model = Survey
    form_class = SurveyForm
    template_name = "surveys/survey_form.html"
    success_url = reverse_lazy("surveys:survey-list")

    def get_form(self, form_class=None):
        form = super().get_form(form_class)

        if self.object.launch_date <= timezone.localdate():
            for field_name in form.fields:
                if field_name != "expiration_date":
                    form.fields[field_name].disabled = True

        return form

class SurveyDeleteView(SurveyOwnerOrManagerMixin, DeleteView):
    model = Survey
    template_name = 'surveys/survey_confirm_delete.html'
    context_object_name = 'survey'
    success_url = reverse_lazy('surveys:survey-list')


class QuestionCreateView(QuestionOwnerOrManagerMixin, CreateView):
    model = Question
    form_class = QuestionForm
    template_name = 'surveys/question_form.html'
    success_url = reverse_lazy('surveys:survey-list')

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        form.fields.pop("survey", None)  # Remove the survey field from the form
        return form

    def form_valid(self, form):
        # Set the survey instance based on the URL parameter
        form.instance.survey = get_object_or_404(Survey, pk=self.kwargs['survey_pk'])
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('surveys:survey-detail', kwargs={'pk': self.object.survey.pk})

class QuestionUpdateView(QuestionOwnerOrManagerMixin, UpdateView):
    model = Question
    form_class = QuestionForm
    template_name = 'surveys/question_form.html'
    success_url = reverse_lazy('surveys:survey-list')

class QuestionDeleteView(QuestionOwnerOrManagerMixin, DeleteView):
    model = Question
    template_name = 'surveys/question_confirm_delete.html'
    context_object_name = 'question'
    success_url = reverse_lazy('surveys:survey-list')


class ChoiceCreateView(CreateView):
    model = Choice
    form_class = ChoiceForm
    template_name = "surveys/choice_form.html"
    success_url = reverse_lazy("surveys:survey-list")

    def get_success_url(self):
        survey_pk = self.request.GET.get("survey_pk", "")

        if (
            survey_pk.isdecimal()
            and Survey.objects.filter(pk=survey_pk).exists()
        ):
            return reverse(
                "surveys:question-create",
                kwargs={"survey_pk": int(survey_pk)},
            )

        return super().get_success_url()

