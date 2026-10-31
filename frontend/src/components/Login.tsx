import { useState, type FormEvent } from 'react'
import { useLogin } from '../api/hooks'
import { ErrorBox, Panel, buttonClass } from './ui'

export function Login() {
  const login = useLogin()
  const [password, setPassword] = useState('')
  const submit = (e: FormEvent) => {
    e.preventDefault()
    login.mutate(password)
  }
  return (
    <div className="mx-auto mt-16 max-w-sm">
      <Panel title="Log in">
        <form onSubmit={submit} className="space-y-4 text-sm">
          <label className="block">
            <span className="mb-1 block font-medium text-slate-700">Demo password</span>
            <input
              type="password"
              required
              autoFocus
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full rounded-md border border-slate-300 px-3 py-2"
            />
          </label>
          {login.isError && <ErrorBox title="Not logged in" message={login.error.message} />}
          <button type="submit" disabled={login.isPending} className={buttonClass}>
            {login.isPending ? 'Checking…' : 'Log in'}
          </button>
        </form>
      </Panel>
    </div>
  )
}
