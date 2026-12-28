# Takt: a Manufacturing Execution System (MES) Shop-Floor Monitor

<p>
  <img alt="C#" height="28" src="https://img.shields.io/badge/C%23-512BD4?style=plastic">
  <img alt=".NET 10" height="28" src="https://img.shields.io/badge/.NET%2010-512BD4?logo=dotnet&amp;logoColor=white&amp;style=plastic">
  <img alt="SQL" height="28" src="https://img.shields.io/badge/SQL-336791?style=plastic">
  <img alt="SQLite" height="28" src="https://img.shields.io/badge/SQLite-003B57?logo=sqlite&amp;logoColor=white&amp;style=plastic">
</p>

Takt reads a shift's event log and tells a support engineer which work center needs attention, and why. It computes overall equipment effectiveness (OEE), downtime, first-pass yield and defect traceability in SQL. Each work center then gets a verdict of OK, WATCH or HOLD with the reasons attached.

## Process

![Figure 1: process flow from the event log to a verdict](docs/figure1_process.svg)

- **Database:** work centers, work orders, a production-event log (RUN and DOWN, with reason codes) and defects by unit serial.
- **OEE:** availability, performance and quality for each work center, multiplied together.
- **Downtime Pareto:** minutes lost by reason code, largest first.
- **Defect genealogy:** the defects recorded on a work order, listed by unit serial and time.
- **Verdict:** HOLD for a stalled work order or low first-pass yield, WATCH for any other missed target.

The [support runbook](RUNBOOK.md) says what to check for each verdict and when to escalate.

## The shift

Shop-floor data at the work-order level is rarely public, so Takt seeds 1 synthetic shift from 06:00 to 14:00. It contains 3 faults for the monitor to catch:

- **CNC-01:** a 45-minute tooling stop.
- **ASSY-02:** a block of high scrap, with 40 units scrapped in 3 hours.
- **TEST-03:** a 30-minute equipment fault, after which production stops.

![Figure 2: timeline of the shift for all 3 work centers](docs/figure2_shift.svg)

## Results

Takt flagged all 3 work centers. ASSY-02 and TEST-03 are on HOLD, and CNC-01 is on WATCH.

![Table 1: OEE, its 3 terms and the verdict for each work center](docs/table1_verdicts.svg)

TEST-03 lost the most time. Its fault took 30 minutes, and the stall that followed took 300 more. The downtime Pareto counts logged stops only, so an engineer who read it alone would start with tooling. Low availability and the stalled work order are what expose TEST-03.

![Figure 3: minutes lost by reason, with the stall shown separately](docs/figure3_lost_minutes.svg)

The full output is in [out/findings.md](out/findings.md).

## Run it

Requires the .NET SDK (built and tested on .NET 10).

```bash
dotnet run
```

The console shows the OEE table and the verdicts. The full report is written to `out/findings.md`.

To redraw the figures from the database (requires Python and matplotlib):

```bash
python make_figures.py
```

## References

- **OEE and the 85% benchmark:** Seiichi Nakajima, *Introduction to TPM*.
- **Equipment states:** SEMI E10 and E79, the standards for equipment states and equipment productivity.
- **MES scope:** ISA-95 and the MESA model, covering work orders, tracking, genealogy and performance analysis.

## Limitations

- The shift is synthetic, so the figures are illustrative.
- The stall is read from the work order's status. Takt doesn't yet detect it from the event log.
- 5 of the 51 units scrapped at ASSY-02 have a defect record, so the genealogy covers a sample.
- Takt covers tracking, performance, genealogy and support triage. Scheduling, labor, inventory and live equipment connections are out of scope.
