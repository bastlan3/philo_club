---
title: About
permalink: /about/
---

# About

We are a small reading group inside the lab. The idea is simple: one short
text per session, read beforehand, then ninety minutes of discussion. Topics
lean toward philosophy of mind and of science, but anything goes if someone
wants to lead it.

## How a session works

- **Before:** read the text. It is usually a paper or a book chapter of
  20–40 pages. If you didn't manage to, come anyway.
- **During:** whoever leads gives a ten-minute summary and a couple of
  questions, then the discussion is open.
- **After:** the leader may add notes or open questions to the session page.

## Joining and proposing a topic

There is no sign-up: just come. To lead a session, tell one of the organisers
which text you want to discuss and roughly when.

{% if site.data.organisers and site.data.organisers.size > 0 %}
## Organisers

<ul class="people">
{% for p in site.data.organisers %}
  <li>{% if p.url %}<a href="{{ p.url }}">{{ p.name }}</a>{% else %}{{ p.name }}{% endif %}{% if p.role %}, {{ p.role }}{% endif %}</li>
{% endfor %}
</ul>
{% endif %}

{% if site.contact_email != "" or site.mailing_list_url != "" %}
## Contact

{% if site.contact_email != "" %}Email: <a href="mailto:{{ site.contact_email }}">{{ site.contact_email }}</a>{% endif %}
{% if site.mailing_list_url != "" %}<br>Mailing list: <a href="{{ site.mailing_list_url }}">join here</a>{% endif %}
{% endif %}
