---
layout: page
permalink: /posts/
title: posts
description: my posts on <a href="https://x.com/ZhongyangLi0124" target="_blank" rel="noopener noreferrer">X (@ZhongyangLi0124)</a>, updated automatically.
nav: true
nav_order: 1
---

<!-- The list comes from _data/x_posts.json, refreshed by bin/fetch_x_posts.py on every deploy (see .github/workflows/deploy.yml). -->

<div class="x-posts">
  {% for post in site.data.x_posts %}
    <div class="x-post">
      {% if post.repost %}
        <div class="x-post-repost"><i class="fa-solid fa-retweet"></i> Reposted</div>
      {% endif %}
      <blockquote class="twitter-tweet" data-dnt="true">
        <p>{{ post.text | truncate: 280 | escape | newline_to_br }}</p>
        &mdash; {{ post.author_name | escape }} (@{{ post.author_handle }})
        <a href="{{ post.url }}">{{ post.date }}</a>
      </blockquote>
    </div>
  {% endfor %}
</div>

<script>
  // Match the embedded posts to the site's light/dark theme, then load X's widget script.
  (function () {
    var theme = document.documentElement.getAttribute("data-theme") === "dark" ? "dark" : "light";
    document.querySelectorAll(".x-posts .twitter-tweet").forEach(function (el) {
      el.setAttribute("data-theme", theme);
    });
    var s = document.createElement("script");
    s.async = true;
    s.src = "https://platform.twitter.com/widgets.js";
    s.charset = "utf-8";
    document.body.appendChild(s);
  })();
</script>
