from django.db import models
from django.utils import timezone


class BlogPost(models.Model):
    title = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, unique=True)
    content = models.TextField(help_text="Markdown content")
    meta_description = models.CharField(max_length=300, blank=True, default="")
    published_at = models.DateTimeField(default=timezone.now)
    is_published = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-published_at"]

    def __str__(self):
        return self.title

    def excerpt(self, length=200):
        """Return plain text excerpt from markdown content."""
        import re
        # Strip markdown formatting for excerpt
        text = re.sub(r"[#*_`\[\]()>~]", "", self.content)
        text = re.sub(r"\n+", " ", text).strip()
        if len(text) > length:
            return text[:length].rsplit(" ", 1)[0] + "..."
        return text
