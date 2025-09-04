// ================================
// File: package.json
// ================================
{
  "name": "chitbot-auth",
  "version": "1.0.0",
  "private": true,
  "type": "module",
  "scripts": {
    "dev": "node server.js"
  },
  "dependencies": {
    "body-parser": "^1.20.2",
    "connect-sqlite3": "^0.9.0",
    "dotenv": "^16.4.5",
    "ejs": "^3.1.10",
    "express": "^4.19.2",
    "express-session": "^1.17.3",
    "passport": "^0.7.0",
    "passport-facebook": "^3.0.0",
    "passport-google-oauth20": "^2.0.0",
    "passport-microsoft": "^0.1.0",
    "sqlite3": "^5.1.7",
    "twilio": "^5.2.4"
  }
}

// ================================
// File: .env (create this in project root; DO NOT commit real secrets)
// ================================
// SESSION
// SESSION_SECRET=super-secret-change-me
// BASE_URL=http://localhost:3000
//
// SQLITE
// DATABASE=chitbot.db
//
// GOOGLE OAUTH
// GOOGLE_CLIENT_ID=your_google_client_id
// GOOGLE_CLIENT_SECRET=your_google_client_secret
//
// FACEBOOK OAUTH
// FACEBOOK_CLIENT_ID=your_facebook_app_id
// FACEBOOK_CLIENT_SECRET=your_facebook_app_secret
//
// MICROSOFT OAUTH
// MICROSOFT_CLIENT_ID=your_microsoft_client_id
// MICROSOFT_CLIENT_SECRET=your_microsoft_client_secret
// MICROSOFT_TENANT=common
//
// TWILIO (for phone OTP)
// TWILIO_ACCOUNT_SID=ACxxxxxxxxxxxxxxxxxxxxxxxxxxxx
// TWILIO_AUTH_TOKEN=xxxxxxxxxxxxxxxxxxxxxxxxxxxx
// TWILIO_VERIFY_SERVICE_SID=VAXxxxxxxxxxxxxxxxxxxxxxx

// ================================
// File: db.js
// ================================
import sqlite3 from 'sqlite3';
import { open } from 'sqlite';

export async function initDB(dbPath) {
  const db = await open({ filename: dbPath, driver: sqlite3.Database });

  await db.exec(`
    PRAGMA foreign_keys = ON;
    CREATE TABLE IF NOT EXISTS users (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      user_id TEXT UNIQUE,
      created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
      preferred_language TEXT DEFAULT 'auto',
      theme TEXT DEFAULT 'light'
    );

    CREATE TABLE IF NOT EXISTS conversations (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      user_id TEXT,
      query TEXT,
      response TEXT,
      response_type TEXT,
      language TEXT,
      created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
      FOREIGN KEY (user_id) REFERENCES users (user_id)
    );

    CREATE TABLE IF NOT EXISTS feedback (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      user_id TEXT,
      rating INTEGER,
      feedback_text TEXT,
      created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
      FOREIGN KEY (user_id) REFERENCES users (user_id)
    );

    CREATE TABLE IF NOT EXISTS user_preferences (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      user_id TEXT,
      preference_key TEXT,
      preference_value TEXT,
      created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
      updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
      FOREIGN KEY (user_id) REFERENCES users (user_id),
      UNIQUE(user_id, preference_key)
    );
  `);

  // Helpers
  await db.run(`CREATE INDEX IF NOT EXISTS idx_users_user_id ON users(user_id);`);

  return db;
}

export async function upsertUser(db, user_id) {
  await db.run(`INSERT OR IGNORE INTO users (user_id) VALUES (?)`, user_id);
  const row = await db.get(`SELECT * FROM users WHERE user_id = ?`, user_id);
  return row;
}

// ================================
// File: auth.js (Passport strategies + routes)
// ================================
import passport from 'passport';
import { Strategy as GoogleStrategy } from 'passport-google-oauth20';
import { Strategy as FacebookStrategy } from 'passport-facebook';
import MicrosoftStrategy from 'passport-microsoft';
import { upsertUser } from './db.js';
import express from 'express';

export function configurePassport(db, baseURL) {
  // Serialize minimal info
  passport.serializeUser((user, done) => {
    done(null, user.user_id);
  });
  passport.deserializeUser(async (user_id, done) => {
    try {
      const row = await db.get(`SELECT * FROM users WHERE user_id = ?`, user_id);
      done(null, row || { user_id });
    } catch (e) {
      done(e);
    }
  });

  // GOOGLE
  passport.use(new GoogleStrategy({
    clientID: process.env.GOOGLE_CLIENT_ID,
    clientSecret: process.env.GOOGLE_CLIENT_SECRET,
    callbackURL: `${baseURL}/auth/google/callback`
  }, async (accessToken, refreshToken, profile, done) => {
    try {
      const user_id = `google:${profile.id}`;
      const user = await upsertUser(db, user_id);
      return done(null, user);
    } catch (e) { return done(e); }
  }));

  // FACEBOOK
  passport.use(new FacebookStrategy({
    clientID: process.env.FACEBOOK_CLIENT_ID,
    clientSecret: process.env.FACEBOOK_CLIENT_SECRET,
    callbackURL: `${baseURL}/auth/facebook/callback`,
    profileFields: ['id', 'emails', 'name']
  }, async (accessToken, refreshToken, profile, done) => {
    try {
      const user_id = `facebook:${profile.id}`;
      const user = await upsertUser(db, user_id);
      return done(null, user);
    } catch (e) { return done(e); }
  }));

  // MICROSOFT
  passport.use(new MicrosoftStrategy({
    clientID: process.env.MICROSOFT_CLIENT_ID,
    clientSecret: process.env.MICROSOFT_CLIENT_SECRET,
    callbackURL: `${baseURL}/auth/microsoft/callback`,
    scope: ['user.read'],
    tenant: process.env.MICROSOFT_TENANT || 'common'
  }, async (accessToken, refreshToken, profile, done) => {
    try {
      const user_id = `microsoft:${profile.id}`;
      const user = await upsertUser(db, user_id);
      return done(null, user);
    } catch (e) { return done(e); }
  }));
}

export function authRouter(db) {
  const router = express.Router();

  // GOOGLE
  router.get('/google', passport.authenticate('google', { scope: ['profile', 'email'] }));
  router.get('/google/callback', passport.authenticate('google', { failureRedirect: '/?err=google' }), (req, res) => {
    res.redirect('/dashboard');
  });

  // FACEBOOK
  router.get('/facebook', passport.authenticate('facebook', { scope: ['email'] }));
  router.get('/facebook/callback', passport.authenticate('facebook', { failureRedirect: '/?err=facebook' }), (req, res) => {
    res.redirect('/dashboard');
  });

  // MICROSOFT
  router.get('/microsoft', passport.authenticate('microsoft', { prompt: 'select_account' }));
  router.get('/microsoft/callback', passport.authenticate('microsoft', { failureRedirect: '/?err=microsoft' }), (req, res) => {
    res.redirect('/dashboard');
  });

  // LOGOUT
  router.post('/logout', (req, res, next) => {
    req.logout(err => {
      if (err) return next(err);
      req.session.destroy(() => res.redirect('/'));
    });
  });

  return router;
}

// ================================
// File: phone.js (Twilio Verify flows)
// ================================
import express from 'express';
import Twilio from 'twilio';
import { upsertUser } from './db.js';

export function phoneRouter(db) {
  const router = express.Router();
  const client = Twilio(process.env.TWILIO_ACCOUNT_SID, process.env.TWILIO_AUTH_TOKEN);
  const verifySid = process.env.TWILIO_VERIFY_SERVICE_SID;

  // Start verification (send OTP)
  router.post('/start', async (req, res) => {
    try {
      const { phone } = req.body;
      if (!phone) return res.status(400).json({ ok: false, error: 'phone required' });
      const v = await client.verify.v2.services(verifySid).verifications.create({ to: phone, channel: 'sms' });
      res.json({ ok: true, status: v.status });
    } catch (e) {
      res.status(500).json({ ok: false, error: e.message });
    }
  });

  // Check verification (confirm OTP)
  router.post('/verify', async (req, res) => {
    try {
      const { phone, code } = req.body;
      if (!phone || !code) return res.status(400).json({ ok: false, error: 'phone and code required' });
      const check = await client.verify.v2.services(verifySid).verificationChecks.create({ to: phone, code });
      if (check.status === 'approved') {
        const user = await upsertUser(db, `phone:${phone}`);
        // Manually create a session
        req.login(user, err => {
          if (err) return res.status(500).json({ ok: false, error: err.message });
          return res.json({ ok: true, redirect: '/dashboard' });
        });
      } else {
        res.status(401).json({ ok: false, error: 'invalid code' });
      }
    } catch (e) {
      res.status(500).json({ ok: false, error: e.message });
    }
  });

  return router;
}

// ================================
// File: server.js (main entry)
// ================================
import express from 'express';
import session from 'express-session';
import SQLiteStoreFactory from 'connect-sqlite3';
import passport from 'passport';
import path from 'path';
import { fileURLToPath } from 'url';
import dotenv from 'dotenv';
import bodyParser from 'body-parser';

import { initDB } from './db.js';
import { configurePassport, authRouter } from './auth.js';
import { phoneRouter } from './phone.js';

dotenv.config();
const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const app = express();
const PORT = process.env.PORT || 3000;
const BASE_URL = process.env.BASE_URL || `http://localhost:${PORT}`;
const DB_PATH = process.env.DATABASE || 'chitbot.db';

// Parse bodies
app.use(bodyParser.json());
app.use(bodyParser.urlencoded({ extended: true }));

// Sessions
const SQLiteStore = SQLiteStoreFactory(session);
app.use(session({
  store: new SQLiteStore({ db: 'sessions.sqlite', dir: __dirname }),
  secret: process.env.SESSION_SECRET || 'dev-secret-change-me',
  resave: false,
  saveUninitialized: false,
  cookie: { httpOnly: true, maxAge: 1000 * 60 * 60 * 24 * 7 }
}));

// Passport
const db = await initDB(DB_PATH);
configurePassport(db, BASE_URL);
app.use(passport.initialize());
app.use(passport.session());

// Static UI
app.use(express.static(path.join(__dirname, 'public')));

// Auth routes
app.use('/auth', authRouter(db));
app.use('/auth/phone', phoneRouter(db));

// Simple login guard
function ensureAuth(req, res, next) {
  if (req.isAuthenticated && req.isAuthenticated()) return next();
  return res.redirect('/');
}

app.get('/dashboard', ensureAuth, (req, res) => {
  res.send(`<html><body style="font-family:sans-serif;">
    <h2>Welcome to Chitbot, ${req.user?.user_id}</h2>
    <p>You're logged in. Build your chat UI here.</p>
    <form method="post" action="/auth/logout"><button>Logout</button></form>
  </body></html>`);
});

app.listen(PORT, () => console.log(`\nChitbot auth running at ${BASE_URL}\n`));

// ================================
// File: public/index.html (login page)
// ================================
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Chitbot Login</title>
  <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="min-h-screen bg-gradient-to-br from-indigo-500 via-purple-500 to-pink-500 flex items-center justify-center p-4">
  <div class="bg-white/90 backdrop-blur rounded-3xl shadow-2xl w-full max-w-md p-8">
    <h1 class="text-3xl font-extrabold text-gray-900 text-center">Welcome to Chitbot</h1>
    <p class="text-gray-500 text-center mt-2">Login to continue</p>

    <div class="mt-8 space-y-3">
      <a href="/auth/google" class="w-full flex items-center justify-center gap-2 bg-red-500 hover:bg-red-600 text-white py-3 rounded-xl transition shadow"> 
        <img src="https://www.svgrepo.com/show/475656/google-color.svg" class="w-5 h-5"/> Continue with Google
      </a>
      <a href="/auth/facebook" class="w-full flex items-center justify-center gap-2 bg-blue-600 hover:bg-blue-700 text-white py-3 rounded-xl transition shadow"> 
        <img src="https://www.svgrepo.com/show/475647/facebook-color.svg" class="w-5 h-5"/> Continue with Facebook
      </a>
      <a href="/auth/microsoft" class="w-full flex items-center justify-center gap-2 bg-gray-900 hover:bg-black text-white py-3 rounded-xl transition shadow"> 
        <img src="https://www.svgrepo.com/show/475623/microsoft-color.svg" class="w-5 h-5"/> Continue with Microsoft
      </a>

      <form id="phoneForm" class="space-y-2 bg-gray-50 p-4 rounded-xl">
        <label class="block text-sm text-gray-600">Phone (with country code, e.g. +91...)</label>
        <input type="tel" name="phone" id="phone" class="w-full border rounded-lg p-2" placeholder="+91xxxxxxxxxx" required />
        <div id="otpArea" class="hidden">
          <label class="block text-sm text-gray-600">Enter OTP</label>
          <input type="text" id="code" class="w-full border rounded-lg p-2" placeholder="6-digit code" />
        </div>
        <button type="submit" class="w-full bg-green-600 hover:bg-green-700 text-white py-2 rounded-lg">Continue with Phone</button>
        <p id="status" class="text-sm text-gray-600"></p>
      </form>
    </div>

    <p class="text-center text-xs text-gray-400 mt-6">By continuing, you agree to our Terms & Privacy.</p>
  </div>

  <script>
    const form = document.getElementById('phoneForm');
    const statusEl = document.getElementById('status');
    const otpArea = document.getElementById('otpArea');

    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const phone = document.getElementById('phone').value.trim();
      const code = document.getElementById('code').value.trim();

      try {
        if (!otpArea.classList.contains('hidden')) {
          // verify
          const r = await fetch('/auth/phone/verify', {
            method: 'POST', headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ phone, code })
          });
          const data = await r.json();
          if (data.ok) {
            window.location.href = data.redirect || '/dashboard';
          } else {
            statusEl.textContent = data.error || 'Invalid code';
          }
          return;
        }

        // start
        const r = await fetch('/auth/phone/start', {
          method: 'POST', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ phone })
        });
        const data = await r.json();
        if (data.ok) {
          statusEl.textContent = 'OTP sent. Check your phone.';
          otpArea.classList.remove('hidden');
        } else {
          statusEl.textContent = data.error || 'Failed to send OTP';
        }
      } catch (err) { statusEl.textContent = err.message; }
    });
  </script>
</body>
</html>
