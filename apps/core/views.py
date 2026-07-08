"""Public website views: home, static pages, contact, search."""
from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.generic import TemplateView

from apps.courses.models import Category, Course
from .forms import ContactForm
from .models import FAQ, Page


class HomeView(TemplateView):
    template_name = "core/home.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        published = Course.objects.published().with_stats()
        ctx["featured_courses"] = published.filter(is_featured=True)[:6]
        ctx["latest_courses"] = published.order_by("-created_at")[:8]
        ctx["categories"] = Category.objects.filter(is_active=True)[:8]
        ctx["total_courses"] = published.count()
        return ctx


class AboutView(TemplateView):
    template_name = "core/about.html"


class ContactView(TemplateView):
    template_name = "core/contact.html"

    def get(self, request, *args, **kwargs):
        return render(request, self.template_name, {"form": ContactForm()})

    def post(self, request, *args, **kwargs):
        form = ContactForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Thanks! Your message has been sent.")
            return redirect("core:contact")
        return render(request, self.template_name, {"form": form})


class FAQView(TemplateView):
    template_name = "core/faq.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["faqs"] = FAQ.objects.filter(is_active=True)
        return ctx


class FlatPageView(TemplateView):
    template_name = "core/page.html"

    def get_context_data(self, slug, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page"] = get_object_or_404(Page, slug=slug, is_published=True)
        return ctx


class SearchView(TemplateView):
    template_name = "core/search.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        q = self.request.GET.get("q", "").strip()
        results = Course.objects.published().with_stats()
        if q:
            results = results.filter(
                Q(title__icontains=q)
                | Q(subtitle__icontains=q)
                | Q(tags__icontains=q)
                | Q(category__name__icontains=q)
                | Q(instructor__first_name__icontains=q)
                | Q(instructor__last_name__icontains=q)
            ).distinct()
        ctx["query"] = q
        ctx["results"] = results
        return ctx
