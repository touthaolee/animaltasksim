import { useParams, useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, ScatterChart, Scatter } from 'recharts'
import api from '../lib/api'

interface Experiment {
  id: number
  run_id: string
  name: string
  description: string | null
  task: string
  agent: string
  status: string
  episodes: number
  seed: number | null
  created_at: string
  started_at: string | null
  completed_at: string | null
  error_message: string | null
}

interface Metric {
  id: number
  experiment_id: number
  metric_type: string
  metric_name: string
  value: number
  metadata: any
}

export default function ExperimentDetailPage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()

  const { data: experiment, isLoading: expLoading } = useQuery<Experiment>({
    queryKey: ['experiment', id],
    queryFn: async () => {
      const response = await api.get(`/api/experiments/${id}`)
      return response.data
    },
  })

  const { data: metrics, isLoading: metricsLoading } = useQuery<Metric[]>({
    queryKey: ['metrics', id],
    queryFn: async () => {
      const response = await api.get(`/api/experiments/${id}/metrics`)
      return response.data
    },
    enabled: !!experiment && experiment.status === 'completed',
  })

  const getStatusBadge = (status: string) => {
    const badges: Record<string, string> = {
      queued: 'badge-queued',
      running: 'badge-running',
      completed: 'badge-completed',
      failed: 'badge-failed',
      cancelled: 'badge-cancelled',
    }
    return badges[status] || 'badge-queued'
  }

  const formatDate = (date: string | null) => {
    if (!date) return 'N/A'
    return new Date(date).toLocaleString()
  }

  const getDuration = () => {
    if (!experiment?.started_at || !experiment?.completed_at) return 'N/A'
    const duration = new Date(experiment.completed_at).getTime() - new Date(experiment.started_at).getTime()
    return `${Math.round(duration / 1000)}s`
  }

  // Process metrics for charts
  const rewardData = metrics
    ?.filter(m => m.metric_type === 'training' && m.metric_name === 'episode_reward')
    .map((m, idx) => ({
      episode: idx + 1,
      reward: m.value,
    })) || []

  const accuracyData = metrics
    ?.filter(m => m.metric_type === 'training' && m.metric_name === 'accuracy')
    .map((m, idx) => ({
      episode: idx + 1,
      accuracy: m.value * 100,
    })) || []

  // Psychometric curve data (example - would come from backend)
  const psychometricData = metrics
    ?.filter(m => m.metric_type === 'psychometric')
    .map(m => ({
      contrast: m.metadata?.contrast || 0,
      rightChoice: m.value * 100,
    })) || []

  if (expLoading) {
    return (
      <div className="flex justify-center items-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
      </div>
    )
  }

  if (!experiment) {
    return (
      <div className="text-center py-12">
        <p className="text-gray-500">Experiment not found</p>
        <button onClick={() => navigate('/')} className="btn btn-primary mt-4">
          Back to Dashboard
        </button>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex justify-between items-start">
        <div>
          <button
            onClick={() => navigate('/')}
            className="text-sm text-blue-600 hover:text-blue-800 mb-2"
          >
            ← Back to Experiments
          </button>
          <h1 className="text-3xl font-bold text-gray-900">{experiment.name}</h1>
          {experiment.description && (
            <p className="mt-1 text-gray-600">{experiment.description}</p>
          )}
        </div>
        <span className={`badge ${getStatusBadge(experiment.status)} text-lg px-4 py-2`}>
          {experiment.status}
        </span>
      </div>

      {/* Metadata Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="card">
          <p className="text-sm text-gray-600">Task</p>
          <p className="text-lg font-semibold text-gray-900 mt-1">{experiment.task}</p>
        </div>
        <div className="card">
          <p className="text-sm text-gray-600">Agent</p>
          <p className="text-lg font-semibold text-gray-900 mt-1">{experiment.agent}</p>
        </div>
        <div className="card">
          <p className="text-sm text-gray-600">Episodes</p>
          <p className="text-lg font-semibold text-gray-900 mt-1">{experiment.episodes}</p>
        </div>
        <div className="card">
          <p className="text-sm text-gray-600">Duration</p>
          <p className="text-lg font-semibold text-gray-900 mt-1">{getDuration()}</p>
        </div>
      </div>

      {/* Error Message */}
      {experiment.error_message && (
        <div className="bg-red-50 border border-red-200 rounded-lg p-4">
          <p className="text-sm font-medium text-red-800">Error:</p>
          <p className="text-sm text-red-700 mt-1">{experiment.error_message}</p>
        </div>
      )}

      {/* Running Indicator */}
      {experiment.status === 'running' && (
        <div className="card">
          <div className="flex items-center space-x-3">
            <div className="animate-spin rounded-full h-5 w-5 border-b-2 border-blue-600"></div>
            <p className="text-sm text-gray-700">Training in progress... Refresh page to see updates.</p>
          </div>
        </div>
      )}

      {/* Charts - Only show for completed experiments */}
      {experiment.status === 'completed' && !metricsLoading && (
        <>
          {/* Reward Chart */}
          {rewardData.length > 0 && (
            <div className="card">
              <h2 className="text-lg font-bold text-gray-900 mb-4">Episode Rewards</h2>
              <ResponsiveContainer width="100%" height={300}>
                <LineChart data={rewardData}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="episode" label={{ value: 'Episode', position: 'insideBottom', offset: -5 }} />
                  <YAxis label={{ value: 'Reward', angle: -90, position: 'insideLeft' }} />
                  <Tooltip />
                  <Legend />
                  <Line type="monotone" dataKey="reward" stroke="#3b82f6" strokeWidth={2} dot={false} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          )}

          {/* Accuracy Chart */}
          {accuracyData.length > 0 && (
            <div className="card">
              <h2 className="text-lg font-bold text-gray-900 mb-4">Training Accuracy</h2>
              <ResponsiveContainer width="100%" height={300}>
                <LineChart data={accuracyData}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="episode" label={{ value: 'Episode', position: 'insideBottom', offset: -5 }} />
                  <YAxis domain={[0, 100]} label={{ value: 'Accuracy (%)', angle: -90, position: 'insideLeft' }} />
                  <Tooltip />
                  <Legend />
                  <Line type="monotone" dataKey="accuracy" stroke="#10b981" strokeWidth={2} dot={false} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          )}

          {/* Psychometric Curve */}
          {psychometricData.length > 0 && (
            <div className="card">
              <h2 className="text-lg font-bold text-gray-900 mb-4">Psychometric Curve</h2>
              <ResponsiveContainer width="100%" height={300}>
                <ScatterChart>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="contrast" label={{ value: 'Stimulus Contrast', position: 'insideBottom', offset: -5 }} />
                  <YAxis domain={[0, 100]} label={{ value: '% Right Choice', angle: -90, position: 'insideLeft' }} />
                  <Tooltip />
                  <Legend />
                  <Scatter name="Performance" data={psychometricData} fill="#8b5cf6" />
                </ScatterChart>
              </ResponsiveContainer>
            </div>
          )}

          {/* Summary Metrics */}
          {metrics && metrics.length > 0 && (
            <div className="card">
              <h2 className="text-lg font-bold text-gray-900 mb-4">Summary Metrics</h2>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                {metrics
                  .filter(m => m.metric_type === 'summary')
                  .map(m => (
                    <div key={m.id} className="border border-gray-200 rounded-lg p-3">
                      <p className="text-xs text-gray-600">{m.metric_name}</p>
                      <p className="text-xl font-bold text-gray-900 mt-1">
                        {typeof m.value === 'number' ? m.value.toFixed(3) : m.value}
                      </p>
                    </div>
                  ))}
              </div>
            </div>
          )}
        </>
      )}

      {/* Metadata */}
      <div className="card">
        <h2 className="text-lg font-bold text-gray-900 mb-4">Experiment Details</h2>
        <dl className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <dt className="text-sm font-medium text-gray-600">Run ID</dt>
            <dd className="text-sm text-gray-900 mt-1 font-mono">{experiment.run_id}</dd>
          </div>
          <div>
            <dt className="text-sm font-medium text-gray-600">Random Seed</dt>
            <dd className="text-sm text-gray-900 mt-1">{experiment.seed ?? 'Not set'}</dd>
          </div>
          <div>
            <dt className="text-sm font-medium text-gray-600">Created At</dt>
            <dd className="text-sm text-gray-900 mt-1">{formatDate(experiment.created_at)}</dd>
          </div>
          <div>
            <dt className="text-sm font-medium text-gray-600">Started At</dt>
            <dd className="text-sm text-gray-900 mt-1">{formatDate(experiment.started_at)}</dd>
          </div>
          <div>
            <dt className="text-sm font-medium text-gray-600">Completed At</dt>
            <dd className="text-sm text-gray-900 mt-1">{formatDate(experiment.completed_at)}</dd>
          </div>
        </dl>
      </div>

      {/* Actions */}
      <div className="flex space-x-3">
        <button
          onClick={() => window.open(`/api/experiments/${id}/download`, '_blank')}
          className="btn btn-secondary"
          disabled={experiment.status !== 'completed'}
        >
          Download Results (.ndjson)
        </button>
        {experiment.status === 'running' && (
          <button className="btn btn-secondary text-red-600 border-red-300 hover:bg-red-50">
            Cancel Experiment
          </button>
        )}
      </div>
    </div>
  )
}
