import { useEffect, useRef, useState } from "react";
import { api } from "./api.js";

const screens = {
  signup: {
    eyebrow: "GET STARTED",
    title: "Bring your people closer.",
    description: "A little space for all the conversations that matter.",
  },
  login: {
    eyebrow: "WELCOME BACK",
    title: "Good to see you again.",
    description: "Your favorite people and conversations are waiting.",
  },
  forgot: {
    eyebrow: "ACCOUNT RECOVERY",
    title: "A fresh start.",
    description: "Enter your email and choose a new password.",
  },
  change: {
    eyebrow: "NEW PASSWORD",
    title: "Make it a good one.",
    description: "Choose a new password to keep your account secure.",
  },
};

const countries = [
  "Australia",
  "Brazil",
  "Canada",
  "France",
  "Germany",
  "India",
  "Ireland",
  "Japan",
  "Mexico",
  "New Zealand",
  "Nigeria",
  "Singapore",
  "South Africa",
  "United Kingdom",
  "United States",
];

function wsUrl(room = "family") {
  const explicit = import.meta.env.VITE_API_BASE_URL;
  if (explicit) {
    const u = new URL(explicit);
    u.protocol = u.protocol === "https:" ? "wss:" : "ws:";
    u.pathname = "/api/ws";
    u.search = `?room=${encodeURIComponent(room)}`;
    return u.toString();
  }
  const proto = window.location.protocol === "https:" ? "wss" : "ws";
  return `${proto}://${window.location.host}/api/ws?room=${encodeURIComponent(room)}`;
}

function App() {
  const [screen, setScreen] = useState("signup");
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [user, setUser] = useState(null);
  const [checkingSession, setCheckingSession] = useState(true);

  // realtime chat state
  const [messages, setMessages] = useState([]);
  const [chatInput, setChatInput] = useState("");
  const [wsStatus, setWsStatus] = useState("disconnected");
  const wsRef = useRef(null);
  const messagesEndRef = useRef(null);

  useEffect(() => {
    let mounted = true;
    api
      .me()
      .then((data) => {
        if (mounted && data?.user) setUser(data.user);
      })
      .catch(() => {
        // not logged in
      })
      .finally(() => {
        if (mounted) setCheckingSession(false);
      });
    return () => {
      mounted = false;
    };
  }, []);

  useEffect(() => {
    if (!user) {
      if (wsRef.current) {
        wsRef.current.close();
        wsRef.current = null;
      }
      setWsStatus("disconnected");
      setMessages([]);
      return;
    }

    const ws = new WebSocket(wsUrl("family"));
    wsRef.current = ws;
    setWsStatus("connecting");

    ws.onopen = () => setWsStatus("connected");
    ws.onclose = () => {
      setWsStatus("disconnected");
      if (wsRef.current === ws) wsRef.current = null;
    };
    ws.onerror = () => setWsStatus("error");
    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        if (data.type === "history") {
          setMessages(Array.isArray(data.messages) ? data.messages : []);
        } else if (data.type === "message") {
          setMessages((prev) => [...prev, data]);
        } else if (data.type === "presence") {
          setMessages((prev) => [
            ...prev,
            {
              id: `p-${Date.now()}-${Math.random()}`,
              type: "presence",
              username: data.username,
              content: data.status === "online" ? "joined the chat" : "left the chat",
              created_at: new Date().toISOString(),
            },
          ]);
        }
      } catch {
        // ignore malformed messages
      }
    };

    return () => {
      ws.close();
    };
  }, [user]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView?.({ behavior: "smooth" });
  }, [messages]);

  function navigate(nextScreen) {
    setScreen(nextScreen);
    setNotice("");
    setError("");
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setNotice("");
    setError("");
    setLoading(true);
    const form = new FormData(event.currentTarget);
    const values = Object.fromEntries(form.entries());

    try {
      if (screen === "signup") {
        const data = await api.signup({
          email: values.email,
          username: values.username,
          phone: values.phone,
          country: values.country || null,
          password: values.password,
        });
        setUser(data.user);
        setNotice("Account created. You're signed in.");
        event.currentTarget.reset();
      } else if (screen === "login") {
        const data = await api.login({
          identifier: values.identifier,
          password: values.password,
        });
        setUser(data.user);
        setNotice("Welcome back! You're signed in.");
        event.currentTarget.reset();
      } else if (screen === "forgot") {
        const data = await api.forgotPassword({
          email: values.email,
          new_password: values.newPassword,
        });
        setNotice(data.message || "Password reset request processed.");
        event.currentTarget.reset();
      } else if (screen === "change") {
        const data = await api.changePassword({
          current_password: values.currentPassword,
          new_password: values.newPassword,
        });
        setNotice(data.message || "Password updated.");
        event.currentTarget.reset();
      }
    } catch (err) {
      setError(err.message || "Something went wrong.");
    } finally {
      setLoading(false);
    }
  }

  async function handleLogout() {
    setError("");
    setNotice("");
    try {
      await api.logout();
    } catch {
      // clear local state anyway
    }
    setUser(null);
    setMessages([]);
    setScreen("login");
  }

  function sendChatMessage(e) {
    e.preventDefault();
    const text = chatInput.trim();
    if (!text || !wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) return;
    wsRef.current.send(JSON.stringify({ type: "message", room_id: "family", content: text }));
    setChatInput("");
  }

  const content = screens[screen];

  return (
    <main className="page-shell">
      <header className="topbar">
        <a
          className="brand"
          href="#signup"
          onClick={(event) => {
            event.preventDefault();
            if (user) return;
            navigate("signup");
          }}
          aria-label="Familychat home"
        >
          <span className="brand-mark" aria-hidden="true">
            <svg viewBox="0 0 32 32" fill="none">
              <path
                d="M5 8.5A3.5 3.5 0 0 1 8.5 5h15A3.5 3.5 0 0 1 27 8.5v9a3.5 3.5 0 0 1-3.5 3.5h-8l-6.5 5v-5h-.5A3.5 3.5 0 0 1 5 17.5v-9Z"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinejoin="round"
              />
              <path
                d="M11 12h10M11 16h6"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
              />
            </svg>
          </span>
          <span>familychat</span>
        </a>
        <span className="topbar-note">
          {user ? `Signed in as ${user.username}` : "A little closer, every day."}
        </span>
      </header>

      <section className="auth-layout" aria-labelledby="page-title">
        <div className="intro-panel">
          <div className="intro-content">
            <span className="eyebrow intro-eyebrow">GOOD THINGS ARE BETTER SHARED</span>
            <h1>Make room for<br />the people who<br /><span>feel like home.</span></h1>
            <p>Catch up, share a moment, and stay close — no matter the distance.</p>
            <div className="conversation-card" aria-hidden="true">
              <div className="conversation-top">
                <span className="avatar avatar-peach">M</span>
                <span className="avatar avatar-blue">J</span>
                <span className="avatar avatar-green">A</span>
                <span className="online-dot" />
                <span className="conversation-label">your people, all here</span>
              </div>
              <div className="message-bubble">
                <span className="bubble-dot" />
                <span className="bubble-dot" />
                <span className="bubble-dot" />
                <span className="message-copy">the group chat is better together</span>
              </div>
            </div>
          </div>
          <div className="intro-footer">
            <span className="footer-sparkle" aria-hidden="true">✦</span>
            <span>Made for your kind of close.</span>
          </div>
        </div>

        <div className="form-panel">
          <div className="form-wrap">
            <div className="mobile-mark" aria-hidden="true">✦</div>

            {checkingSession ? (
              <div className="form-heading">
                <span className="eyebrow">PLEASE WAIT</span>
                <h2 id="page-title">Checking your session...</h2>
                <p>One moment while we reconnect you.</p>
              </div>
            ) : user ? (
              <>
                <div className="form-heading">
                  <span className="eyebrow">FAMILY ROOM</span>
                  <h2 id="page-title">Hi, {user.username}.</h2>
                  <p>Real-time chat is live. Messages are shared with everyone in the room.</p>
                </div>

                <div className="chat-card">
                  <div className="chat-meta">
                    <span className={`ws-dot ws-${wsStatus}`} aria-hidden="true" />
                    <span className="chat-meta-text">
                      {wsStatus === "connected" ? "Live now" : wsStatus === "connecting" ? "Connecting..." : "Offline"}
                    </span>
                    <span className="chat-room"># family</span>
                  </div>

                  <div className="chat-messages" aria-live="polite">
                    {messages.length === 0 && (
                      <p className="chat-empty">No messages yet. Say hello to your people.</p>
                    )}
                    {messages.map((m) => (
                      <div
                        key={m.id || `${m.created_at}-${m.username}-${Math.random()}`}
                        className={`chat-message ${m.type === "presence" ? "is-presence" : ""} ${m.user_id === user.id ? "is-own" : ""}`}
                      >
                        {m.type === "presence" ? (
                          <p className="chat-presence"><strong>{m.username}</strong> {m.content}</p>
                        ) : (
                          <>
                            <div className="chat-message-top">
                              <span className="chat-author">{m.username}</span>
                              <span className="chat-time">
                                {m.created_at ? new Date(m.created_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }) : ""}
                              </span>
                            </div>
                            <p className="chat-text">{m.content}</p>
                          </>
                        )}
                      </div>
                    ))}
                    <div ref={messagesEndRef} />
                  </div>

                  <form className="chat-compose" onSubmit={sendChatMessage}>
                    <input
                      type="text"
                      value={chatInput}
                      onChange={(e) => setChatInput(e.target.value)}
                      placeholder="Write a message..."
                      maxLength={2000}
                      aria-label="Message"
                    />
                    <button className="chat-send" type="submit" disabled={wsStatus !== "connected" || !chatInput.trim()}>
                      Send
                    </button>
                  </form>
                </div>

                <div className="account-actions">
                  <button className="text-button" type="button" onClick={() => navigate("change")}>
                    Change password
                  </button>
                  <button className="text-button" type="button" onClick={handleLogout}>
                    Log out
                  </button>
                </div>

                {screen === "change" && (
                  <form className="auth-form auth-form-compact" onSubmit={handleSubmit}>
                    <PasswordField name="currentPassword" label="Current password" autoComplete="current-password" />
                    <PasswordField name="newPassword" label="New password" autoComplete="new-password" />
                    <button className="submit-button" type="submit" disabled={loading}>
                      {loading ? "Saving..." : "Save new password"} <span aria-hidden="true">→</span>
                    </button>
                    {error && <p className="form-error" role="alert">{error}</p>}
                    {notice && <p className="form-notice" role="status">{notice}</p>}
                  </form>
                )}
              </>
            ) : (
              <>
                <div className="form-heading">
                  <span className="eyebrow">{content.eyebrow}</span>
                  <h2 id="page-title">{content.title}</h2>
                  <p>{content.description}</p>
                </div>

                {screen === "signup" && (
                  <form className="auth-form" onSubmit={handleSubmit}>
                    <label className="field">
                      <span>Email address</span>
                      <input type="email" name="email" placeholder="you@example.com" autoComplete="email" required />
                    </label>
                    <label className="field">
                      <span>Username</span>
                      <input type="text" name="username" placeholder="yourname" autoComplete="username" minLength={3} maxLength={30} required />
                    </label>
                    <label className="field">
                      <span>Phone number</span>
                      <input type="tel" name="phone" placeholder="+1 (555) 000-0000" autoComplete="tel" required />
                    </label>
                    <label className="field">
                      <span>Country <span className="optional">(optional)</span></span>
                      <select name="country" defaultValue="">
                        <option value="">Choose your country</option>
                        {countries.map((country) => (
                          <option key={country} value={country}>{country}</option>
                        ))}
                        <option value="other">Other</option>
                      </select>
                    </label>
                    <PasswordField name="password" label="Password" autoComplete="new-password" />
                    <button className="submit-button" type="submit" disabled={loading}>
                      {loading ? "Creating account..." : "Create your account"} <span aria-hidden="true">→</span>
                    </button>
                    {error && <p className="form-error" role="alert">{error}</p>}
                    {notice && <p className="form-notice" role="status">{notice}</p>}
                    <p className="switch-prompt">
                      Already part of the chat?{" "}
                      <button className="text-button" type="button" onClick={() => navigate("login")}>Log in</button>
                    </p>
                  </form>
                )}

                {screen === "login" && (
                  <form className="auth-form" onSubmit={handleSubmit}>
                    <label className="field">
                      <span>Username or email</span>
                      <input type="text" name="identifier" placeholder="Your username or email" autoComplete="username" required />
                    </label>
                    <PasswordField name="password" label="Password" autoComplete="current-password" />
                    <div className="form-utility">
                      <span>Welcome back, friend.</span>
                      <button className="text-button" type="button" onClick={() => navigate("forgot")}>Forgot password?</button>
                    </div>
                    <button className="submit-button" type="submit" disabled={loading}>
                      {loading ? "Logging in..." : "Log in"} <span aria-hidden="true">→</span>
                    </button>
                    {error && <p className="form-error" role="alert">{error}</p>}
                    {notice && <p className="form-notice" role="status">{notice}</p>}
                    <p className="switch-prompt">
                      New around here?{" "}
                      <button className="text-button" type="button" onClick={() => navigate("signup")}>Create an account</button>
                    </p>
                  </form>
                )}

                {screen === "forgot" && (
                  <form className="auth-form" onSubmit={handleSubmit}>
                    <label className="field">
                      <span>Email address</span>
                      <input type="email" name="email" placeholder="you@example.com" autoComplete="email" required />
                    </label>
                    <PasswordField name="newPassword" label="New password" autoComplete="new-password" />
                    <button className="submit-button" type="submit" disabled={loading}>
                      {loading ? "Resetting..." : "Reset password"} <span aria-hidden="true">→</span>
                    </button>
                    {error && <p className="form-error" role="alert">{error}</p>}
                    {notice && <p className="form-notice" role="status">{notice}</p>}
                    <p className="switch-prompt">
                      Remembered it?{" "}
                      <button className="text-button" type="button" onClick={() => navigate("login")}>Back to log in</button>
                    </p>
                  </form>
                )}

                {screen === "change" && (
                  <form className="auth-form" onSubmit={handleSubmit}>
                    <p className="form-note">Log in first to change your password securely.</p>
                    <PasswordField name="currentPassword" label="Current password" autoComplete="current-password" />
                    <PasswordField name="newPassword" label="New password" autoComplete="new-password" />
                    <button className="submit-button" type="submit" disabled={loading}>
                      {loading ? "Saving..." : "Save new password"} <span aria-hidden="true">→</span>
                    </button>
                    {error && <p className="form-error" role="alert">{error}</p>}
                    {notice && <p className="form-notice" role="status">{notice}</p>}
                    <p className="switch-prompt">
                      Need to sign in?{" "}
                      <button className="text-button" type="button" onClick={() => navigate("login")}>Back to log in</button>
                    </p>
                  </form>
                )}

                <div className="screen-links" aria-label="Authentication screens">
                  <button type="button" onClick={() => navigate("signup")} aria-current={screen === "signup" ? "page" : undefined}>Sign up</button>
                  <span aria-hidden="true">·</span>
                  <button type="button" onClick={() => navigate("login")} aria-current={screen === "login" ? "page" : undefined}>Log in</button>
                  <span aria-hidden="true">·</span>
                  <button type="button" onClick={() => navigate("forgot")} aria-current={screen === "forgot" ? "page" : undefined}>Forgot password</button>
                  <span aria-hidden="true">·</span>
                  <button type="button" onClick={() => navigate("change")} aria-current={screen === "change" ? "page" : undefined}>Change password</button>
                </div>
              </>
            )}
          </div>
          <footer className="form-footer">
            <span>© 2025 Familychat</span>
            <span className="footer-separator">•</span>
            <span>A softer kind of social.</span>
          </footer>
        </div>
      </section>
    </main>
  );
}

function PasswordField({ name, label, autoComplete }) {
  const [visible, setVisible] = useState(false);

  return (
    <label className="field">
      <span>{label}</span>
      <span className="password-input">
        <input
          type={visible ? "text" : "password"}
          name={name}
          placeholder="At least 8 characters"
          autoComplete={autoComplete}
          minLength={8}
          required
        />
        <button
          className="password-toggle"
          type="button"
          onClick={() => setVisible(!visible)}
          aria-label={visible ? "Hide password" : "Show password"}
        >
          {visible ? "Hide" : "Show"}
        </button>
      </span>
    </label>
  );
}

export default App;
