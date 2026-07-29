# Phase 11 Job Orchestration

Jobs can be submitted with a priority from `0` to `100`, an optional ISO-8601 schedule containing a UTC offset, and a maximum attempt count from `1` to `11`.

Lower numeric priorities run first. Jobs with the same priority preserve FIFO order. Scheduled jobs remain delayed until their due time. On application recovery, unfinished jobs are requeued with their stored priority and schedule.

The administrator-only orchestration status endpoint reports the queue snapshot and worker health. Queue pause prevents workers from receiving new work; active processing is not interrupted. Queue resume restores delivery.
