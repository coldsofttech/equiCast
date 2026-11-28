import { EmptyState } from '../components/EmptyState.jsx';

const USER_NAME = 'ColdSoft';

function greeting(date = new Date()) {
  const hour = date.getHours();
  if (hour < 12) return 'Good morning';
  if (hour < 18) return 'Good afternoon';
  return 'Good evening';
}

export function Dashboard() {
  return (
    <>
      <section className="welcome">
        <h1 className="greeting">
          {greeting()}, {USER_NAME}
        </h1>
        <p className="muted">Hope you&apos;re having a good day</p>
      </section>

      <section aria-labelledby="dashboard-title">
        <h2 id="dashboard-title" className="page-title">
          Dashboard
        </h2>
        <p className="muted">Every account you&apos;re tracking, at a glance.</p>
        <EmptyState
          title="No accounts yet"
          description="Create an account to start tracking pies and holdings against it."
          action="Create an account"
        />
      </section>

      <section aria-labelledby="goals-title">
        <h2 id="goals-title" className="section-title">
          Goals
        </h2>
        <EmptyState
          title="No active goals"
          description="Set a goal and map accounts or pies to it to track progress toward it."
          action="Set a goal"
        />
      </section>
    </>
  );
}
