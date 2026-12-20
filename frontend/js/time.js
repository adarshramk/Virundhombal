// Logical seconds are independent of rendering frequency and HTTP latency.
export function now(run, wall = Date.now()) {
  if (run.view.state !== "RUNNING") return run.view.now;
  // Keep a high-water mark when the device clock moves backwards.
  return (run.last = Math.max(
    run.view.now,
    run.last ?? 0,
    wallSeconds(run.origin, wall),
  ));
}
export function breakLog(events, time) {
  const open = {},
    finished = [];
  function end(cook, at) {
    const b = open[cook];
    finished.push({ ...b, end: at });
    delete open[cook];
  }
  for (const e of events) {
    for (const b of Object.values(open)) if (b.end <= e.at) end(b.cook, b.end);
    const cook = e.target;
    if (e.kind === "BREAK_STARTED")
      open[cook] = { cook, start: e.at, end: e.at + e.seconds };
    if (e.kind === "BREAK_EXTENDED" && open[cook]) open[cook].end += e.seconds;
    if (["BREAK_ENDED", "COOK_UNAVAILABLE"].includes(e.kind) && open[cook])
      end(cook, e.at);
    if (e.kind === "SCHEDULE_ACCEPTED" && e.request?.cook)
      open[e.request.cook] = {
        cook: e.request.cook,
        start: e.at,
        end: e.request.break_until,
      };
  }
  const total = [...finished, ...Object.values(open)].reduce(
    (n, b) => n + Math.max(0, Math.min(time, b.end) - b.start),
    0,
  );
  return { open, total };
}
export function needsDecision(proposal, baseline, blocked = false) {
  return (
    blocked ||
    proposal.completion == null ||
    proposal.buffers.delay > baseline + 30
  );
}
export function localDate(date = new Date()) {
  return [
    date.getFullYear(),
    String(date.getMonth() + 1).padStart(2, "0"),
    String(date.getDate()).padStart(2, "0"),
  ].join("-");
}
export function dayStart(date = new Date()) {
  return new Date(
    date.getFullYear(),
    date.getMonth(),
    date.getDate(),
  ).getTime();
}
export function wallSeconds(origin, wall = Date.now()) {
  return Math.floor((wall - origin) / 1000);
}
// Plan times are local wall readings. Session timestamps measure elapsed seconds
// since the local midnight that opened the session, including across DST changes.
export function civilTime(seconds, date = new Date()) {
  return new Date(
    date.getFullYear(),
    date.getMonth(),
    date.getDate(),
    0,
    0,
    seconds,
  ).getTime();
}
export function serviceClock(run, value) {
  if (value == null) return "Waiting for an update";
  const opts = { timeZone: run.zone };
  const date = new Date(run.origin + value * 1000);
  const next =
    date.toLocaleDateString("en-US", opts) !==
    new Date(run.origin).toLocaleDateString("en-US", opts);
  return (
    date.toLocaleTimeString("en-US", {
      ...opts,
      hour: "numeric",
      minute: "2-digit",
    }) + (next ? " next day" : "")
  );
}
export function wallLabel(origin, value, zone) {
  if (value == null) return "Waiting for an update";
  const date = new Date(origin + value * 1000);
  return date.toLocaleString("en-US", {
    timeZone: zone,
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
  });
}
export function summary(run) {
  const { snapshot, completed, now: finish, buffer } = run.view;
  const { events, plan } = snapshot;
  const starts = plan.tasks.map((r) => r.start),
    ends = plan.tasks.map((r) => r.finish);
  const planned = Math.max(...ends) - Math.min(...starts);
  const count = (kind) => events.filter((e) => e.kind === kind).length;
  const cooks = activityTotals(run);
  return {
    cooks,
    id: run.view.session_id,
    mode: run.mode,
    dishes: run.recipes.length,
    names: run.recipes.map((r) => r.name),
    tasks: Object.keys(completed).length,
    planned,
    breakTime: (run.activities??[]).reduce((n,a)=>n+(a.kind==="break"?a.end-a.start:0),0)+(
      run.view.break_history?.reduce(
        (sum, b) => sum + (b.end ?? Math.min(finish, b.until)) - b.start,
        0,
      ) ?? breakLog(events, finish).total),
    elapsed: finish - events[0].at,
    deadline: plan.inputs.kitchen.deadline,
    finish,
    consumed: buffer?.consumed || 0,
    delay: buffer?.delay || 0,
    breaks:
      count("BREAK_STARTED") +
      events.filter((e) => e.kind === "SCHEDULE_ACCEPTED" && e.request?.cook)
        .length,
    extensions: count("TASK_EXTENDED"),
    extra: events.reduce(
      (n, e) => n + (e.kind === "TASK_EXTENDED" ? e.seconds : 0),
      0,
    ),
    recoveries: count("SCHEDULE_ACCEPTED"),
  };
}
export function recordHistory(recent, run) {
  if (run.mode !== "real" || run.view.state !== "COMPLETED") return recent;
  const entry = summary(run);
  return [
    { ...entry, at: run.origin + entry.finish * 1000 },
    ...recent.filter((x) => x.id !== entry.id),
  ].slice(0, 5);
}

// Only the pending personal choice belongs to the browser. The completion
// timestamp and occupied units come from the confirmed event projection.
export function earlyChoice(row, at) {
  if (!row || at >= row.finish) return null;
  return {
    task: row.task_id,
    finish: row.finish,
    estimate: row.finish - row.start,
    actual: at - row.start,
    saved: row.finish - at,
  };
}
export function cookStatus(s, cook) {
  const { offline, breaks, occupied } = s.resources;
  if (offline.includes(cook)) return "Unavailable";
  if (breaks[cook]) return "On break";
  if (occupied[cook]) return "Working";
  return "Available";
}

// Personal activities consume only an existing gap. They never reserve resources.
export function switchActivity(run,cook,kind,at){
 const slot=run.early[cook];
 if(!slot?.until)return;
 const end=Math.min(at,slot.until);
 if(![undefined,null,"break","cleanup","organise"].includes(kind))return;
 if(slot.kind && end>slot.start)(run.activities??=[]).push({cook,kind:slot.kind,start:slot.start,end});
 slot.kind=kind;
 slot.start=end;
 if(end===slot.until)delete run.early[cook];
}
export function reconcile(run,at){
 const s=run.view;
 for(const [cook,slot] of Object.entries(run.early)){
 const next=Object.values(s.accepted).filter(r=>!s.active[r.task_id]&&!s.completed[r.task_id]&&r.allocations.Cook?.includes(cook)).sort((a,b)=>a.start-b.start)[0];
 const end=Math.min(slot.until??Infinity,next?.start??at);
 if(!slot.task||!next||end<=at||s.resources.occupied[cook]||s.resources.breaks[cook]||s.resources.offline.includes(cook)||s.state==="COMPLETED"){
 switchActivity(run,cook,null,Math.min(at,end));
 delete run.early[cook];
 }else{
 slot.until=end;
 slot.next=next.task_id;
 }
 }
}
export function activityTotals(run){
 const s=run.view,events=s.snapshot.events, result={};
 for(let i=1;i<=s.snapshot.plan.inputs.kitchen.cooks;i++){
 const cook="Cook-"+i, totals=result[cook]={cooking:0,break:0,cleanup:0,organise:0,idle:0};
 let available=s.now-events[0].at;
 for(const e of events)if(e.target===cook){
 if(e.kind==="COOK_UNAVAILABLE")available-=s.now-e.at;
 if(e.kind==="COOK_AVAILABLE")available+=s.now-e.at;
 }
 for(const r of [...(s.work_segments??[]), ...Object.values(s.completed)])if(r.allocations?.Cook?.includes(cook))totals.cooking+=r.finish-r.start;
 for(const b of s.break_history??[])if(b.cook===cook) totals.break+=(b.end??Math.min(s.now,b.until))-b.start;
 for(const a of run.activities??[])if(a.cook===cook) totals[a.kind]+=a.end-a.start;
 totals.idle=Math.max(0,available-totals.cooking-totals.break-totals.cleanup-totals.organise);
 }
 return result;
}
