import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import api from '../lib/api'
import CreateExperimentModal from '../components/CreateExperimentModal'

interface Experiment {
  id: number
  run_id: string
  name: string
  description: string | null
  task: string
  agent: string
  status: 'queued' | 'running' | 'paused' | 'completed' | 'failed' | 'cancelled'
  episodes: number
  created_at: string
  started_at: string | null
  completed_at: string | null
}

interface ExperimentsResponse {
  experiments: Experiment[]
  total: number
  page: number
  limit: number
}

export default function DashboardPage() {
  const [isModalOpen, setIsModalOpen] = useState(false)
  const [page, setPage] = useState(1)
  
  const { data, isLoading, refetch } = useQuery<ExperimentsResponse>({
    queryKey: ['experiments', page],
    queryFn: async () => {
      const response = await api.get(`/api/experiments?page=${page}&limit=10`)
      return response.data
    },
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

  const getDuration = (started: string | null, completed: string | null) => {
    if (!started || !completed) return 'N/A'
    const duration = new Date(completed).getTime() - new Date(started).getTime()
    return `${Math.round(duration / 1000)}s`
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">Experiments</h1>
          <p className="mt-1 text-sm text-gray-600">
            Train and evaluate AI agents on behavioral tasks
          </p>
        </div>
        <button
          onClick={() => setIsModalOpen(true)}
          className="btn btn-primary"
        >
          + New Experiment
        </button>
      </div>

      {/* Stats Cards */}
      {data && (
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <div className="card">
            <p className="text-sm text-gray-600">Total Experiments</p>
            <p className="text-2xl font-bold text-gray-900 mt-1">{data.total}</p>
          </div>
          <div className="card">
            <p className="text-sm text-gray-600">Running</p>
            <p className="text-2xl font-bold text-blue-600 mt-1">
              {data.experiments.filter(e => e.status === 'running').length}
            </p>
          </div>
          <div className="card">
            <p className="text-sm text-gray-600">Completed</p>
            <p className="text-2xl font-bold text-green-600 mt-1">
              {data.experiments.filter(e => e.status === 'completed').length}
            </p>
          </div>
          <div className="card">
            <p className="text-sm text-gray-600">Failed</p>
            <p className="text-2xl font-bold text-red-600 mt-1">
              {data.experiments.filter(e => e.status === 'failed').length}
            </p>
          </div>
        </div>
      )}

      {/* Experiments Table */}
      <div className="card overflow-hidden p-0">
        {isLoading ? (
          <div className="p-12 text-center">
            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto"></div>
          </div>
        ) : data?.experiments.length === 0 ? (
          <div className="p-12 text-center">
            <p className="text-gray-500">No experiments yet. Create your first one!</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-gray-200">
              <thead className="bg-gray-50">
                <tr>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Name
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Task / Agent
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Status
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Episodes
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Duration
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Created
                  </th>
                  <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Actions
                  </th>
                </tr>
              </thead>
              <tbody className="bg-white divide-y divide-gray-200">
                {data?.experiments.map((experiment) => (
                  <tr key={experiment.id} className="hover:bg-gray-50">
                    <td className="px-6 py-4">
                      <div>
                        <div className="text-sm font-medium text-gray-900">
                          {experiment.name}
                        </div>
                        {experiment.description && (
                          <div className="text-sm text-gray-500">
                            {experiment.description}
                          </div>
                        )}
                      </div>
                    </td>
                    <td className="px-6 py-4">
                      <div className="text-sm text-gray-900">{experiment.task}</div>
                      <div className="text-sm text-gray-500">{experiment.agent}</div>
                    </td>
                    <td className="px-6 py-4">
                      <span className={`badge ${getStatusBadge(experiment.status)}`}>
                        {experiment.status}
                      </span>
                    </td>
                    <td className="px-6 py-4 text-sm text-gray-900">
                      {experiment.episodes}
                    </td>
                    <td className="px-6 py-4 text-sm text-gray-500">
                      {getDuration(experiment.started_at, experiment.completed_at)}
                    </td>
                    <td className="px-6 py-4 text-sm text-gray-500">
                      {formatDate(experiment.created_at)}
                    </td>
                    <td className="px-6 py-4 text-right text-sm font-medium">
                      <Link
                        to={`/experiments/${experiment.id}`}
                        className="text-blue-600 hover:text-blue-900"
                      >
                        View Details
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Pagination */}
      {data && data.total > 10 && (
        <div className="flex justify-center space-x-2">
          <button
            onClick={() => setPage(p => Math.max(1, p - 1))}
            disabled={page === 1}
            className="btn btn-secondary"
          >
            Previous
          </button>
          <span className="px-4 py-2 text-sm text-gray-700">
            Page {page} of {Math.ceil(data.total / 10)}
          </span>
          <button
            onClick={() => setPage(p => p + 1)}
            disabled={page >= Math.ceil(data.total / 10)}
            className="btn btn-secondary"
          >
            Next
          </button>
        </div>
      )}

      {/* Create Experiment Modal */}
      <CreateExperimentModal
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        onSuccess={() => {
          setIsModalOpen(false)
          refetch()
        }}
      />
    </div>
  )
}
