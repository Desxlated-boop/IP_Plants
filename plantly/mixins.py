"""Общие настройки классовых представлений."""


class DataMixin:
    paginate_by = 10
    title_page = "IP Plants"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title_page"] = self.title_page
        return context
