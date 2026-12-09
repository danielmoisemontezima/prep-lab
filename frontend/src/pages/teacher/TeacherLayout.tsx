import { NavLink, Outlet } from "react-router-dom";

export default function TeacherLayout() {
  return (
    <div className="teacher-layout">
      <nav className="sidebar" aria-label="Teacher">
        <NavLink to="/teacher" end>Overview</NavLink>
        <NavLink to="/teacher/exercises">Exercises</NavLink>
        <NavLink to="/teacher/submissions">Submissions</NavLink>
        <NavLink to="/teacher/students">Students</NavLink>
        <NavLink to="/teacher/analytics">Analytics</NavLink>
      </nav>
      <Outlet />
    </div>
  );
}
