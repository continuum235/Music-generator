import { useEffect, useRef } from 'react'

export default function GenerationQueue({ jobs }) {
  if (jobs.length === 0) return null

  return (
    <div className="generation-queue">
      <h3 className="section-title">Active Queue ({jobs.length})</h3>
      {jobs.map((job) => (
        <QueueItem key={job.job_id} job={job} />
      ))}
    </div>
  )
}

function QueueItem({ job }) {
  const progressRef = useRef(null)

  useEffect(() => {
    if (progressRef.current) {
      progressRef.current.style.width = `${job.progress}%`
    }
  }, [job.progress])

  const statusClass = job.status === 'failed' ? 'failed' : job.status === 'completed' ? 'completed' : ''

  return (
    <div className={`queue-item ${statusClass}`}>
      <div className="queue-item-header">
        <span className="queue-status">{job.status}</span>
        <span className="queue-id">{job.job_id.slice(0, 8)}</span>
      </div>
      <div className="progress-bar">
        <div ref={progressRef} className={`fill ${job.status === 'failed' ? 'fill-error' : ''}`} style={{ width: `${job.progress}%` }} />
      </div>
      <div className={`status-text ${job.status === 'failed' ? 'error-text' : ''}`}>
        {job.message}
        {job.error && `: ${job.error}`}
      </div>
    </div>
  )
}
