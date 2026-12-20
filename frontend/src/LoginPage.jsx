import { useRef, useState } from "react";

export default function LoginPage({ onLoginSuccess }) {
  const [mode, setMode] = useState("login"); // "login" | "register"
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [rememberMe, setRememberMe] = useState(true);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const cardRef = useRef(null);
  const [spot, setSpot] = useState({ x: 50, y: 50, active: false });
  const [tilt, setTilt] = useState({ rx: 0, ry: 0 });

  const handleMouseMove = (e) => {
    const el = cardRef.current;
    if (!el) return;
    const rect = el.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;
    const px = (x / rect.width) * 100;
    const py = (y / rect.height) * 100;
    const ry = ((x - rect.width / 2) / (rect.width / 2)) * 2.4;
    const rx = -((y - rect.height / 2) / (rect.height / 2)) * 2.4;
    setSpot({ x: px, y: py, active: true });
    setTilt({ rx, ry });
  };

  const handleMouseLeave = () => {
    setSpot((prev) => ({ ...prev, active: false }));
    setTilt({ rx: 0, ry: 0 });
  };

  const getStrength = (pwd) => {
    if (!pwd) return 0;
    let score = 0;
    if (pwd.length >= 6) score += 1;
    if (pwd.length >= 10) score += 1;
    if (/[A-Z]/.test(pwd) && /[0-9]/.test(pwd)) score += 1;
    if (/[^A-Za-z0-9]/.test(pwd)) score += 1;
    return score;
  };

  const strengthScore = getStrength(password);
  const strengthColors = ["#1e293b", "#f43f5e", "#f59e0b", "#10b981", "#34d399"];

  const handleSubmit = (e) => {
    e.preventDefault();
    setError("");

    const cleanEmail = email.trim().toLowerCase();
    if (!cleanEmail || !cleanEmail.includes("@")) {
      setError("Please enter a valid email address.");
      return;
    }
    if (password.length < 6) {
      setError("Password must be at least 6 characters long.");
      return;
    }
    if (mode === "register" && fullName.trim().length < 2) {
      setError("Please enter your full name.");
      return;
    }

    setSubmitting(true);

    setTimeout(() => {
      const usersDb = JSON.parse(localStorage.getItem("mm_users_db") || "{}");

      if (mode === "register") {
        if (usersDb[cleanEmail]) {
          setSubmitting(false);
          setError("An account with this email already exists. Please Sign In.");
          return;
        }
        const newUser = {
          name: fullName.trim(),
          email: cleanEmail,
          password,
          role: "Equity Research Analyst",
        };
        usersDb[cleanEmail] = newUser;
        localStorage.setItem("mm_users_db", JSON.stringify(usersDb));
        setSubmitting(false);
        onLoginSuccess({ name: newUser.name, email: newUser.email, role: newUser.role }, rememberMe);
        return;
      }

      const existing = usersDb[cleanEmail];
      if (existing) {
        if (existing.password !== password) {
          setSubmitting(false);
          setError("Incorrect password. Please try again.");
          return;
        }
        setSubmitting(false);
        onLoginSuccess({ name: existing.name, email: existing.email, role: existing.role }, rememberMe);
        return;
      }

      const derivedName = cleanEmail
        .split("@")[0]
        .replace(/[._-]+/g, " ")
        .replace(/\b\w/g, (c) => c.toUpperCase());

      setSubmitting(false);
      onLoginSuccess(
        {
          name: derivedName || "Research Analyst",
          email: cleanEmail,
          role: "Equity Research Analyst",
        },
        rememberMe
      );
    }, 450);
  };

  return (
    <div className="login-universe">
      {/* Ambient Lighting, Precision Grid & Flowing Market Wave */}
      <div className="login-glow login-glow-1" />
      <div className="login-glow login-glow-2" />
      <div className="login-grid-overlay" />

      <svg className="login-wave-svg" viewBox="0 0 1440 340" preserveAspectRatio="none" aria-hidden="true">
        <defs>
          <linearGradient id="loginAreaFill" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#10b981" stopOpacity="0.14" />
            <stop offset="100%" stopColor="#10b981" stopOpacity="0" />
          </linearGradient>
          <linearGradient id="loginLineStroke" x1="0" y1="0" x2="1" y2="0">
            <stop offset="0%" stopColor="#38bdf8" stopOpacity="0.1" />
            <stop offset="50%" stopColor="#34d399" stopOpacity="0.42" />
            <stop offset="100%" stopColor="#38bdf8" stopOpacity="0.1" />
          </linearGradient>
        </defs>
        <path
          d="M0,260 C240,220 360,290 600,210 C840,130 1020,190 1240,115 C1340,80 1400,95 1440,85 L1440,340 L0,340 Z"
          fill="url(#loginAreaFill)"
        />
        <path
          className="login-wave-line"
          d="M0,260 C240,220 360,290 600,210 C840,130 1020,190 1240,115 C1340,80 1400,95 1440,85"
          fill="none"
          stroke="url(#loginLineStroke)"
          strokeWidth="2"
        />
      </svg>

      {/* Centered Flagship Auth Card with 3D Tilt & Cursor Spotlight */}
      <div className="login-card-wrapper">
        <div
          ref={cardRef}
          className="login-card"
          onMouseMove={handleMouseMove}
          onMouseLeave={handleMouseLeave}
          style={{
            transform: `perspective(1100px) rotateX(${tilt.rx}deg) rotateY(${tilt.ry}deg)`,
          }}
        >
          <div
            className="login-cursor-spotlight"
            style={{
              opacity: spot.active ? 1 : 0,
              background: `radial-gradient(380px circle at ${spot.x}% ${spot.y}%, rgba(52, 211, 153, 0.14), rgba(56, 189, 248, 0.06) 40%, transparent 72%)`,
            }}
          />
          <div className="login-top-accent" />

          {/* Brand Header */}
          <div className="login-brand-header">
            <div className="login-logo-ring">
              <div className="login-logo-mark">M</div>
            </div>
            <h1>
              Market<span>Mind</span>
            </h1>
            <p>Institutional Equity Research · NSE &amp; BSE</p>
          </div>

          {/* Sliding Pill Switcher */}
          <div className="login-tabs">
            <div
              className="login-tab-indicator"
              style={{
                transform: mode === "login" ? "translateX(0%)" : "translateX(100%)",
              }}
            />
            <button
              type="button"
              className={mode === "login" ? "active" : ""}
              onClick={() => {
                setMode("login");
                setError("");
              }}
            >
              Sign In
            </button>
            <button
              type="button"
              className={mode === "register" ? "active" : ""}
              onClick={() => {
                setMode("register");
                setError("");
              }}
            >
              Create Account
            </button>
          </div>

          {error && <div className="login-alert">{error}</div>}

          <form onSubmit={handleSubmit} className="login-form">
            {mode === "register" && (
              <div className="login-group">
                <label htmlFor="login-fullname">Full Name</label>
                <div className="login-input-shell">
                  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
                    <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2" />
                    <circle cx="12" cy="7" r="4" />
                  </svg>
                  <input
                    id="login-fullname"
                    type="text"
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder="Enter your full name"
                    autoComplete="name"
                  />
                </div>
              </div>
            )}

            <div className="login-group">
              <label htmlFor="login-email">Email Address</label>
              <div className="login-input-shell">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
                  <rect x="2" y="4" width="20" height="16" rx="3" />
                  <path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7" />
                </svg>
                <input
                  id="login-email"
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="name@example.com"
                  autoComplete="email"
                />
              </div>
            </div>

            <div className="login-group">
              <label htmlFor="login-password">Password</label>
              <div className="login-input-shell has-toggle">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
                  <rect x="3" y="11" width="18" height="11" rx="2" />
                  <path d="M7 11V7a5 5 0 0 1 10 0v4" />
                </svg>
                <input
                  id="login-password"
                  type={showPassword ? "text" : "password"}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Enter your password"
                  autoComplete={mode === "login" ? "current-password" : "new-password"}
                />
                <button
                  type="button"
                  className="login-eye-btn"
                  onClick={() => setShowPassword((prev) => !prev)}
                  aria-label={showPassword ? "Hide password" : "Show password"}
                >
                  {showPassword ? "Hide" : "Show"}
                </button>
              </div>

              {mode === "register" && (
                <div className="login-strength-meter">
                  {[1, 2, 3, 4].map((step) => (
                    <span
                      key={step}
                      style={{
                        background:
                          strengthScore >= step ? strengthColors[strengthScore] : "#162338",
                      }}
                    />
                  ))}
                </div>
              )}
            </div>

            <div className="login-meta-row">
              <label className="login-checkbox">
                <input
                  type="checkbox"
                  checked={rememberMe}
                  onChange={(e) => setRememberMe(e.target.checked)}
                />
                <span>Keep me signed in</span>
              </label>
            </div>

            <button type="submit" className="login-primary-btn" disabled={submitting}>
              {submitting ? (
                <span className="btn-spinner-row">
                  <i className="mini-spinner" /> Authenticating...
                </span>
              ) : mode === "login" ? (
                "Sign In to MarketMind →"
              ) : (
                "Create Account →"
              )}
            </button>
          </form>

          <div className="login-footer-note">
            <span className="secure-dot" /> Encrypted Analyst Session
          </div>
        </div>
      </div>
    </div>
  );
}