import { useState } from 'react'
import axios from 'axios'

const API = 'http://127.0.0.1:8000/api'

export default function App() {
  const [scriptText, setScriptText] = useState('')
  const [outputFolder, setOutputFolder] = useState('')
  const [narrationPath, setNarrationPath] = useState('')
  const [transcriptText, setTranscriptText] = useState('')
  const [matches, setMatches] = useState([])
  const [progress, setProgress] = useState(0)
  const [status, setStatus] = useState('Idle')

  const chooseOutput = async () => {
    const path = await window.electronAPI?.pickOutputFolder?.()
    if (path) setOutputFolder(path)
  }

  const onTranscriptUpload = async (event) => {
    const file = event.target.files?.[0]
    if (!file) return
    setTranscriptText(await file.text())
  }

  const runMatching = async () => {
    setStatus('Searching stock videos...')
    setProgress(25)
    const { data } = await axios.post(`${API}/search-match`, { script_text: scriptText })
    setMatches(data.matches)
    setProgress(60)
    setStatus('Select clips or render now.')
  }

  const replaceWithAlternative = (sentenceIndex, altIndex) => {
    setMatches((prev) =>
      prev.map((m, idx) => {
        if (idx !== sentenceIndex) return m
        return { ...m, selected_clip: m.alternatives[altIndex] || m.selected_clip }
      })
    )
  }

  const reSearchSentence = async (sentenceIndex) => {
    const sentence = matches[sentenceIndex].sentence
    const { data } = await axios.post(`${API}/search-match`, { script_text: `${sentence}.` })
    const refreshed = data.matches[0]
    setMatches((prev) => prev.map((m, idx) => (idx === sentenceIndex ? refreshed : m)))
  }

  const renderVideo = async () => {
    setStatus('Rendering video with FFmpeg...')
    setProgress(75)
    const payload = {
      output_folder: outputFolder,
      output_filename: 'final_video.mp4',
      sentence_matches: matches,
      narration_audio_path: narrationPath || null,
      transcript_text: transcriptText || null
    }
    const { data } = await axios.post(`${API}/render`, payload)
    setProgress(100)
    setStatus(`Done: ${data.output_video_path}`)
  }

  return (
    <div className="app">
      <h1>Script to Narrated Video</h1>
      <textarea
        rows={10}
        placeholder="Paste script text..."
        value={scriptText}
        onChange={(e) => setScriptText(e.target.value)}
      />

      <div className="row">
        <label>Narration audio path:</label>
        <input value={narrationPath} onChange={(e) => setNarrationPath(e.target.value)} placeholder="C:\\path\\narration.mp3" />
      </div>

      <div className="row">
        <label>Transcript file:</label>
        <input type="file" accept=".txt" onChange={onTranscriptUpload} />
      </div>

      <div className="row">
        <button onClick={chooseOutput}>Pick Output Folder</button>
        <span>{outputFolder || 'No folder selected'}</span>
      </div>

      <div className="row">
        <button disabled={!scriptText} onClick={runMatching}>Generate</button>
        <button disabled={!matches.length || !outputFolder} onClick={renderVideo}>Render Final Video</button>
      </div>

      <progress max="100" value={progress} />
      <p>{status}</p>

      <table>
        <thead>
          <tr>
            <th>Sentence</th>
            <th>Clip preview</th>
            <th>Match score</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {matches.map((match, idx) => (
            <tr key={idx}>
              <td>{match.sentence}</td>
              <td>
                {match.selected_clip?.preview_url ? (
                  <a href={match.selected_clip.preview_url} target="_blank" rel="noreferrer">Preview</a>
                ) : 'N/A'}
              </td>
              <td>{match.selected_clip?.score?.toFixed(3) || '0.000'}</td>
              <td>
                <button onClick={() => reSearchSentence(idx)}>Re-search</button>
                <select onChange={(e) => replaceWithAlternative(idx, Number(e.target.value))} defaultValue="">
                  <option value="" disabled>Select alternative</option>
                  {match.alternatives.map((alt, altIdx) => (
                    <option key={alt.clip_id + altIdx} value={altIdx}>
                      {alt.source} ({(alt.score || 0).toFixed(3)})
                    </option>
                  ))}
                </select>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
