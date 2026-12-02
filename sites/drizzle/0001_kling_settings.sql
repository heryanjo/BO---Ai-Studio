CREATE TABLE kling_settings (
  owner TEXT PRIMARY KEY NOT NULL,
  model TEXT NOT NULL,
  encrypted_key TEXT NOT NULL,
  connection TEXT NOT NULL
);
