import { NavLink, Link } from "react-router-dom";
export function Brand() {
  return (
    <strong className="brand">
      <svg
        aria-hidden
        width="34"
        height="30"
        viewBox="0 0 34 30"
        fill="currentColor"
      >
        <path d="M0 13h34v4H0zM3 7h4v16H3zm6-5h5v26H9zm11 0h5v26h-5zm7 5h4v16h-4z" />
      </svg>
      IronIQ
    </strong>
  );
}
export default function Navbar() {
  return (
    <header>
      <div className="bar">
        <Link to="/">
          <Brand />
        </Link>
        <nav>
          <NavLink to="/dashboard">Dashboard</NavLink>
          <NavLink to="/workouts/history">History</NavLink>
          <NavLink to="/profile">Profile</NavLink>
        </nav>
        <Link className="button" to="/workouts/new">
          + Log workout
        </Link>
      </div>
    </header>
  );
}
