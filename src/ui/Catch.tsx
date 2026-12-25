import { Component, type ReactNode } from 'react'

/** A page with nothing on it but a sentence and the way on. */
export const Plain = ({ title, children }: { title: string; children: ReactNode }) => <div className="wrap plain"><h1>{title}</h1>{children}</div>

/** What a visitor reads when something did not arrive, with the one thing that helps. */
export const Lost = ({ what = '' }: { what?: string }) => (
  <div className="lost"><p>{what && `${what} did not load. `}The connection may have dropped, or the site may have changed since you opened it.</p>
    <button className="act" onClick={() => location.reload()}>Try again</button></div>
)

/** If a room breaks, say so and leave the way out open. Without this, one error would blank the whole museum. `or` stands in for a single part of a page. */
export class Catch extends Component<{ at: string; or?: ReactNode; children: ReactNode }, { broke: boolean }> {
  state = { broke: false }
  static getDerivedStateFromError() { return { broke: true } }
  componentDidUpdate(was: { at: string }) { if (was.at !== this.props.at && this.state.broke) this.setState({ broke: false }) }
  render() { return !this.state.broke ? this.props.children : this.props.or ?? <Plain title="This room did not open"><Lost /></Plain> }
}
