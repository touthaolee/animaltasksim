import { useState, FormEvent } from 'react'
import { useMutation } from '@tanstack/react-query'
import api from '../lib/api'

interface CreateExperimentModalProps {
  isOpen: boolean
  onClose: () => void
  onSuccess: () => void
}

interface ExperimentPayload {
  name: string
  description?: string
  task: string
  agent: string
  episodes: number
  seed?: number
  trials_per_episode?: number
  tags?: string[]
}

export default function CreateExperimentModal({ isOpen, onClose, onSuccess }: CreateExperimentModalProps) {
  const [formData, setFormData] = useState({
    name: '',
    description: '',
    task: 'ibl_2afc',
    agent: 'sticky_q',
    episodes: 5,
    seed: 42,
  })

  const mutation = useMutation({
    mutationFn: async (data: ExperimentPayload) => {
      const response = await api.post('/api/experiments', data)
      return response.data
    },
    onSuccess: () => {
      onSuccess()
      setFormData({
        name: '',
        description: '',
        task: 'ibl_2afc',
        agent: 'sticky_q',
        episodes: 5,
        seed: 42,
      })
    },
  })

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault()
    const payload: ExperimentPayload = {
      ...formData,
      description: formData.description || undefined,
    }
    mutation.mutate(payload)
  }

  if (!isOpen) return null

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
      <div className="bg-white rounded-lg shadow-xl max-w-2xl w-full mx-4 max-h-[90vh] overflow-y-auto">
        {/* Header */}
        <div className="px-6 py-4 border-b border-gray-200">
          <h2 className="text-xl font-bold text-gray-900">Create New Experiment</h2>
          <p className="mt-1 text-sm text-gray-600">
            Configure and queue a new training run
          </p>
        </div>

        {/* Form */}
        <form onSubmit={handleSubmit} className="p-6 space-y-4">
          {mutation.isError && (
            <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg text-sm">
              {(mutation.error as any)?.response?.data?.detail || 'Failed to create experiment'}
            </div>
          )}

          <div>
            <label htmlFor="name" className="block text-sm font-medium text-gray-700">
              Experiment Name *
            </label>
            <input
              id="name"
              type="text"
              required
              className="input mt-1"
              value={formData.name}
              onChange={(e) => setFormData({ ...formData, name: e.target.value })}
              placeholder="e.g., Mouse 2AFC Training Run 1"
            />
          </div>

          <div>
            <label htmlFor="description" className="block text-sm font-medium text-gray-700">
              Description
            </label>
            <textarea
              id="description"
              className="input mt-1"
              rows={3}
              value={formData.description}
              onChange={(e) => setFormData({ ...formData, description: e.target.value })}
              placeholder="Optional description of this experiment..."
            />
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label htmlFor="task" className="block text-sm font-medium text-gray-700">
                Task *
              </label>
              <select
                id="task"
                className="input mt-1"
                value={formData.task}
                onChange={(e) => setFormData({ ...formData, task: e.target.value })}
              >
                <option value="ibl_2afc">IBL 2-AFC (Mouse)</option>
                <option value="rdm_macaque">RDM (Macaque)</option>
              </select>
              <p className="mt-1 text-xs text-gray-500">
                {formData.task === 'ibl_2afc' ? 'International Brain Laboratory 2-alternative forced choice task' : 'Random dot motion task for macaques'}
              </p>
            </div>

            <div>
              <label htmlFor="agent" className="block text-sm font-medium text-gray-700">
                Agent *
              </label>
              <select
                id="agent"
                className="input mt-1"
                value={formData.agent}
                onChange={(e) => setFormData({ ...formData, agent: e.target.value })}
              >
                <option value="sticky_q">Sticky-Q</option>
                <option value="ppo">PPO</option>
                <option value="bayes_observer">Bayesian Observer</option>
              </select>
              <p className="mt-1 text-xs text-gray-500">
                {formData.agent === 'sticky_q' ? 'Q-learning with stickiness term' : 
                 formData.agent === 'ppo' ? 'Proximal Policy Optimization' :
                 'Bayesian observer with sensory noise'}
              </p>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label htmlFor="episodes" className="block text-sm font-medium text-gray-700">
                Episodes *
              </label>
              <input
                id="episodes"
                type="number"
                min={1}
                max={100}
                required
                className="input mt-1"
                value={formData.episodes}
                onChange={(e) => setFormData({ ...formData, episodes: parseInt(e.target.value) })}
              />
              <p className="mt-1 text-xs text-gray-500">
                Number of training episodes (1-100)
              </p>
            </div>

            <div>
              <label htmlFor="seed" className="block text-sm font-medium text-gray-700">
                Random Seed
              </label>
              <input
                id="seed"
                type="number"
                className="input mt-1"
                value={formData.seed}
                onChange={(e) => setFormData({ ...formData, seed: parseInt(e.target.value) })}
                placeholder="42"
              />
              <p className="mt-1 text-xs text-gray-500">
                For reproducibility (optional)
              </p>
            </div>
          </div>

          {/* Footer */}
          <div className="flex justify-end space-x-3 pt-4 border-t border-gray-200">
            <button
              type="button"
              onClick={onClose}
              className="btn btn-secondary"
              disabled={mutation.isPending}
            >
              Cancel
            </button>
            <button
              type="submit"
              className="btn btn-primary"
              disabled={mutation.isPending}
            >
              {mutation.isPending ? 'Creating...' : 'Create & Queue'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
