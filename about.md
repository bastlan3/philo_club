---
title: About
permalink: /about/
editable: true
---

# About

Lorem ipsum dolor sit amet, consectetur adipiscing elit. Integer nec odio.
Praesent libero. Sed cursus ante dapibus diam. Sed nisi. Nulla quis sem at
nibh elementum imperdiet.

## Lorem ipsum

- **Duis sagittis:** ipsum praesent mauris, fusce nec tellus sed augue
  semper porta.
- **Mauris massa:** vestibulum lacinia arcu eget nulla. Class aptent taciti
  sociosqu ad litora torquent.
- **Per conubia:** nostra, per inceptos himenaeos. Curabitur sodales ligula
  in libero.

## Dolor sit amet

Sed dignissim lacinia nunc. Curabitur tortor. Pellentesque nibh. Aenean quam.
In scelerisque sem at dolor. Maecenas mattis.

{% if site.data.organisers and site.data.organisers.size > 0 %}
## Organisers

<ul class="people">
{% for p in site.data.organisers %}
  <li>{% if p.url %}<a href="{{ p.url }}">{{ p.name }}</a>{% else %}{{ p.name }}{% endif %}{% if p.role %}, {{ p.role }}{% endif %}</li>
{% endfor %}
</ul>
{% endif %}

{% if site.contact_email != "" %}
## Contact

<a href="mailto:{{ site.contact_email }}">{{ site.contact_email }}</a>
{% endif %}
