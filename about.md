---
title: About
permalink: /about/
editable: true
---

# About

{{ site.description }}

## How it works

- **Sessions:** the [Sessions]({{ '/sessions/' | relative_url }}) page lists what is coming up and what we have already discussed.
- **Suggesting something:** members add texts, videos and podcasts to [Readings]({{ '/readings/' | relative_url }}). Any of them might become a session.
- **Joining:** sign in with Google at the top of the page, then press *Request membership*. An organiser reviews the request. Members can also read the session notes.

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
