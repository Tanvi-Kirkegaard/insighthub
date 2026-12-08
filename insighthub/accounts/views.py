from django.contrib.auth.models import Group
from django.db import transaction
from django.urls import reverse_lazy
from django.views.generic import CreateView

from .forms import UserRegistrationForm


class UserRegistrationView(CreateView):
    form_class = UserRegistrationForm
    template_name = "accounts/register.html"
    success_url = reverse_lazy("accounts:login")

    @transaction.atomic
    def form_valid(self, form):
        response = super().form_valid(form)

        contributors = Group.objects.get(
            name="Survey Contributors"
        )

        self.object.groups.add(contributors)

        return response