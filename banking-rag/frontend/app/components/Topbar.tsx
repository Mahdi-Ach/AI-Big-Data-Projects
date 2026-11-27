interface TopbarProps {
  title: string;
  description?: string;
  userEmail?: string;
  badge?: string;
}

export default function Topbar({
  title,
  description,
  userEmail,
  badge,
}: TopbarProps) {
  return (
    <header className="topbar">
      <div className="topbar-heading">
        <h1>{title}</h1>

        {description && (
          <p>{description}</p>
        )}
      </div>

      <div className="topbar-actions">
        {badge && (
          <span className="topbar-badge">
            {badge}
          </span>
        )}

        {userEmail && (
          <div className="topbar-user">
            <div className="user-avatar">
              {userEmail.charAt(0).toUpperCase()}
            </div>

            <span>{userEmail}</span>
          </div>
        )}
      </div>
    </header>
  );
}
