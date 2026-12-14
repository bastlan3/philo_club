-- Optional placeholder content (lorem ipsum). Run after schema.sql.
-- Dates are relative to the moment you run it: one past session, two upcoming.
-- Delete these rows from the website or the Table Editor when you add real ones.

insert into public.sessions (title, starts_at, lead, description, readings) values
(
  'Lorem ipsum dolor sit amet',
  date_trunc('day', now()) - interval '18 days' + interval '17 hours',
  'Lorem Ipsum',
  'Consectetur adipiscing elit, sed do eiusmod tempor incididunt ut labore et dolore magna aliqua.',
  '[{"author": "Marcus Tullius", "title": "De finibus bonorum et malorum", "year": 1914, "url": "https://example.org/lorem"}]'
),
(
  'Ut enim ad minim veniam',
  date_trunc('day', now()) + interval '10 days' + interval '17 hours',
  'Dolor Sit',
  'Quis nostrud exercitation ullamco laboris nisi ut aliquip ex ea commodo consequat.',
  '[{"author": "Duis Aute", "title": "Irure dolor in reprehenderit", "year": 1998, "url": "https://example.org/ipsum"},
    {"author": "Velit Esse", "title": "Cillum dolore eu fugiat", "optional": true, "note": "sections 1–2"}]'
),
(
  'Excepteur sint occaecat',
  date_trunc('day', now()) + interval '24 days' + interval '17 hours',
  'Amet Consectetur',
  'Sunt in culpa qui officia deserunt mollit anim id est laborum.',
  '[{"author": "Nulla Pariatur", "title": "Cupidatat non proident", "year": 1991}]'
);

insert into public.session_notes (session_id, summary)
select id,
  E'Lorem ipsum dolor sit amet, consectetur adipiscing elit. Integer nec odio praesent libero.\n\nSed cursus ante dapibus diam. Sed nisi. Nulla quis sem at nibh elementum imperdiet.\n\nOpen questions:\n– Duis sagittis ipsum?\n– Praesent mauris, fusce nec tellus sed augue semper porta?'
from public.sessions
where title = 'Lorem ipsum dolor sit amet';
