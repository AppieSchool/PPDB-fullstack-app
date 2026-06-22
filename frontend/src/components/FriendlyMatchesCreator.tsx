import { useEffect, useMemo, useState } from "react";
import {
  SPORT_ORDER,
  STEPS,
  formatPersonName,
  isFutureDateTime,
  resolveSportKey,
} from "./friendlyMatchesShared";
import type {
  CandidateUser,
  ProfileResponse,
  Step,
  SportKey,
  SportOption,
} from "./friendlyMatchesShared";

type FriendlyMatchesCreatorProps = {
  me: ProfileResponse | null;
  loggedInUser: string | null;
  token: string | null;
  showMessage: (message: string, type: "success" | "error") => void;
  clearMessage: () => void;
};

/**
 * Props for the FriendlyMatchesCreator component.
 * 
 * @typedef {Object} FriendlyMatchesCreatorProps
 * @property {ProfileResponse | null} me - The current user's profile data.
 * @property {string | null} loggedInUser - The display name of the current user.
 * @property {string | null} token - The authentication token.
 * @property {(message: string, type: "success" | "error") => void} showMessage - Callback to display feedback messages.
 * @property {() => void} clearMessage - Callback to clear messages.
 */

/**
 * A multi-step wizard component for creating friendly matches and inviting other players.
 * 
 * @param {FriendlyMatchesCreatorProps} props - The component props.
 * @returns {JSX.Element} The rendered FriendlyMatchesCreator component.
 */
export default function FriendlyMatchesCreator({
  me,
  loggedInUser,
  token,
  showMessage,
  clearMessage,
}: FriendlyMatchesCreatorProps) {
  const [step, setStep] = useState<Step>(1);
  const [selectedSport, setSelectedSport] = useState<SportOption | null>(null);
  const [candidates, setCandidates] = useState<CandidateUser[]>([]);
  const [sports, setSports] = useState<SportOption[]>([]);
  const [usersLoading, setUsersLoading] = useState(false);
  const [usersError, setUsersError] = useState("");
  const [sportsLoading, setSportsLoading] = useState(false);
  const [sportsError, setSportsError] = useState("");
  const [teammateIds, setTeammateIds] = useState<number[]>([]);
  const [opponentIds, setOpponentIds] = useState<number[]>([]);
  const [teammateDraftId, setTeammateDraftId] = useState<number | "">("");
  const [opponentDraftId, setOpponentDraftId] = useState<number | "">("");
  const [playedAt, setPlayedAt] = useState("");
  const [durationMinutes, setDurationMinutes] = useState(90);
  const [notes, setNotes] = useState("");
  const [rulesText, setRulesText] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const sportOptions = useMemo(
    () =>
      SPORT_ORDER.map((sport) => ({
        key: sport.key,
        label: sport.label,
        icon: sport.icon,
        desc: sport.desc,
        sportId: sports.find((s) => s.key === sport.key)?.sportId ?? 0,
        teamSize: sport.teamSize,
      })),
    [sports]
  );

  useEffect(() => {
    if (!token) {
      setSports([]);
      return;
    }
    (async () => {
      setSportsLoading(true);
      setSportsError("");
      try {
        const res = await fetch("/api/friendly-matches/sports", {
          headers: { Authorization: `Bearer ${token}` },
        });
        if (!res.ok) {
          setSportsError("Could not load sports.");
          return;
        }
        const data = await res.json();
        const byKey = new Map<SportKey, SportOption>();
        for (const sport of (data.sports || []) as Array<{ id: number; name: string; team_size: number }>) {
          if (sport.team_size !== 1 && sport.team_size !== 2) continue;
          const key = resolveSportKey(sport);
          if (!key) continue;
          byKey.set(key, {
            key,
            label: key === "padel" ? "Padel" : "Tennis",
            sportId: sport.id,
            teamSize: sport.team_size as 1 | 2,
          });
        }
        const resolved: SportOption[] = [];
        for (const entry of SPORT_ORDER) {
          const match = byKey.get(entry.key);
          if (match) resolved.push(match);
        }
        setSports(resolved);
      } catch {
        setSportsError("Could not load sports.");
      } finally {
        setSportsLoading(false);
      }
    })();
  }, [token]);

  useEffect(() => {
    if (!token) {
      setCandidates([]);
      return;
    }
    (async () => {
      setUsersLoading(true);
      setUsersError("");
      try {
        const res = await fetch("/api/friendly-matches/candidates", {
          headers: { Authorization: `Bearer ${token}` },
        });
        if (!res.ok) {
          setUsersError("Could not load players.");
          return;
        }
        const data = await res.json();
        setCandidates(
          (data.candidates || []).map((candidate: CandidateUser) => ({
            id: candidate.id,
            first_name: candidate.first_name,
            last_name: candidate.last_name,
            email: candidate.email,
          }))
        );
      } catch {
        setUsersError("Could not load players.");
      } finally {
        setUsersLoading(false);
      }
    })();
  }, [token]);

  const nameById = useMemo(() => {
    const map = new Map<number, string>();
    for (const user of candidates) map.set(user.id, formatPersonName(user));
    if (me) map.set(me.id, formatPersonName(me));
    return map;
  }, [candidates, me]);

  const selectedIds = useMemo(() => [...teammateIds, ...opponentIds], [teammateIds, opponentIds]);

  const availableTeammates = useMemo(() => {
    const blocked = new Set<number>(selectedIds);
    if (me) blocked.add(me.id);
    return candidates.filter((user) => !blocked.has(user.id));
  }, [candidates, selectedIds, me]);

  const availableOpponents = useMemo(() => {
    const blocked = new Set<number>(selectedIds);
    if (me) blocked.add(me.id);
    return candidates.filter((user) => !blocked.has(user.id));
  }, [candidates, selectedIds, me]);

  const playersAreValid = () => {
    if (!me || !selectedSport) return false;
    if (opponentIds.length < 1) return false;
    if (1 + teammateIds.length > 2) return false;
    if (opponentIds.length > 2) return false;
    const ids = [me.id, ...teammateIds, ...opponentIds];
    return new Set(ids).size === ids.length;
  };

  const detailsAreValid = () => isFutureDateTime(playedAt) && durationMinutes >= 30 && durationMinutes <= 300;

  const playersValidationMessage = () => {
    if (!me || !selectedSport) return "Select a sport and players.";
    if (opponentIds.length < 1) return "Add at least one opponent to Side B.";
    if (1 + teammateIds.length > 2) return "Side A can have at most 2 players.";
    if (opponentIds.length > 2) return "Side B can have at most 2 players.";
    const ids = [me.id, ...teammateIds, ...opponentIds];
    if (new Set(ids).size !== ids.length) return "Each player may only be selected once.";
    return "";
  };

  const canGoNext = () => {
    if (step === 1) return !!selectedSport && selectedSport.sportId > 0;
    if (step === 2) return playersAreValid();
    if (step === 3) return detailsAreValid();
    return false;
  };

  const resetPlayers = () => {
    setTeammateIds([]);
    setOpponentIds([]);
    setTeammateDraftId("");
    setOpponentDraftId("");
  };

  const resetWizard = () => {
    setStep(1);
    setSelectedSport(null);
    resetPlayers();
    setPlayedAt("");
    setDurationMinutes(90);
    setNotes("");
    setRulesText("");
  };

  const onSelectSport = (sport: SportOption) => {
    setSelectedSport(sport);
    resetPlayers();
    setStep(2);
  };

  const nextStep = () => {
    if (!canGoNext()) {
      showMessage(
        step === 2
          ? playersValidationMessage()
          : step === 3
            ? "Choose a future date and time."
            : "Select a sport first.",
        "error"
      );
      return;
    }
    setStep((prev) => Math.min(4, prev + 1) as Step);
  };

  const prevStep = () => setStep((prev) => Math.max(1, prev - 1) as Step);

  const addTeammate = () => {
    if (typeof teammateDraftId !== "number") return;
    setTeammateIds((prev) => (prev.includes(teammateDraftId) ? prev : [...prev, teammateDraftId]));
    setTeammateDraftId("");
  };

  const addOpponent = () => {
    if (typeof opponentDraftId !== "number") return;
    setOpponentIds((prev) => (prev.includes(opponentDraftId) ? prev : [...prev, opponentDraftId]));
    setOpponentDraftId("");
  };

  const removeTeammate = (id: number) => setTeammateIds((prev) => prev.filter((value) => value !== id));
  const removeOpponent = (id: number) => setOpponentIds((prev) => prev.filter((value) => value !== id));

  const buildPlayersPayload = () => {
    if (!me) return [];
    return [
      { user_id: me.id, side: "A" },
      ...teammateIds.map((id) => ({ user_id: id, side: "A" })),
      ...opponentIds.map((id) => ({ user_id: id, side: "B" })),
    ];
  };

  const submitInvite = async () => {
    if (!token || !selectedSport || !playersAreValid() || !detailsAreValid()) {
      showMessage("Check your selection and try again.", "error");
      return;
    }
    const resolvedSportId =
      sports.find((sport) => sport.key === selectedSport.key)?.sportId ?? selectedSport.sportId;
    if (!resolvedSportId) {
      showMessage("Sport could not be resolved. Try again.", "error");
      return;
    }

    setSubmitting(true);
    clearMessage();
    try {
      const payload: {
        sport_id: number;
        played_at: string;
        duration_minutes: number;
        players: Array<{ user_id: number; side: string }>;
        notes?: string;
        rules_text?: string;
      } = {
        sport_id: resolvedSportId,
        played_at: new Date(playedAt).toISOString(),
        duration_minutes: durationMinutes,
        players: buildPlayersPayload(),
      };
      if (notes.trim()) payload.notes = notes.trim();
      if (rulesText.trim()) payload.rules_text = rulesText.trim();

      const res = await fetch("/api/friendly-matches", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify(payload),
      });
      const data = await res.json();
      if (!res.ok) {
        showMessage(data.message || data.error || "Could not create friendly match.", "error");
        return;
      }
      showMessage("Friendly match created. Players invited.", "success");
      resetWizard();
    } catch {
      showMessage("Server unavailable.", "error");
    } finally {
      setSubmitting(false);
    }
  };

  const initials = (name: string) => name.split(" ").map((word) => word[0]).slice(0, 2).join("").toUpperCase();
  const meName = me ? formatPersonName(me) : loggedInUser || "You";

  return (
    <>
      <div className="fm-heading">
        <h1>Friendly Match</h1>
        <span>Step {step} of 4</span>
      </div>

      <div className="fm-stepper">
        {STEPS.map((label, index) => {
          const currentStep = index + 1;
          const cls = currentStep < step ? "done" : currentStep === step ? "active" : "";
          return (
            <div key={label} className={`fm-step-item ${cls}`}>
              <div className="fm-step-dot">{currentStep < step ? "OK" : currentStep}</div>
              <div className="fm-step-label">{label}</div>
            </div>
          );
        })}
      </div>

      {step === 1 && (
        <div className="fm-card">
          <div className="fm-card-title">Choose your sport</div>
          <div className="fm-card-sub">Which sport do you want to play?</div>

          {sportsLoading ? (
            <p className="fm-loading">Loading sports...</p>
          ) : sportsError ? (
            <p className="fm-error">{sportsError}</p>
          ) : sports.length === 0 ? (
            <p className="fm-error">No sports are available for friendly matches yet.</p>
          ) : (
            <div className="fm-sport-grid">
              {sportOptions
                .filter((sport) => sport.sportId > 0)
                .map((sport) => (
                  <button key={sport.key} className="fm-sport-btn" onClick={() => onSelectSport(sport)}>
                    <span className="fm-sport-icon">{sport.icon}</span>
                    <span className="fm-sport-name">{sport.label}</span>
                    <span className="fm-sport-desc">{sport.desc}</span>
                  </button>
                ))}
            </div>
          )}
        </div>
      )}

      {step === 2 && selectedSport && (
        <div className="fm-card">
          <div className="fm-card-title">Select players</div>
          <div className="fm-card-sub">
            {selectedSport.label} - maximum 2 players per side, minimum 1 opponent
          </div>

          {usersLoading && <p className="fm-loading">Loading players...</p>}
          {!!usersError && <p className="fm-error">{usersError}</p>}

          <div className="fm-sides">
            <div>
              <div className="fm-side-label">
                Side A <span className="fm-side-label-badge">Your team</span>
              </div>

              <div className="fm-you-card">
                <div className="fm-you-avatar">{initials(meName)}</div>
                <div>
                  <div className="fm-you-name">{meName}</div>
                  <div className="fm-you-tag">You</div>
                </div>
              </div>

              {teammateIds.length > 0 && (
                <div className="fm-chip-list">
                  {teammateIds.map((id) => (
                    <div key={id} className="fm-chip">
                      <span>{nameById.get(id) || `User ${id}`}</span>
                      <button className="fm-chip-remove" onClick={() => removeTeammate(id)}>
                        x
                      </button>
                    </div>
                  ))}
                </div>
              )}

              <div className="fm-select-row">
                <select
                  aria-label="Add teammate"
                  value={teammateDraftId}
                  onChange={(e) => setTeammateDraftId(e.target.value ? Number(e.target.value) : "")}
                >
                  <option value="">Add teammate...</option>
                  {availableTeammates.map((user) => (
                    <option key={user.id} value={user.id}>
                      {formatPersonName(user)}
                    </option>
                  ))}
                </select>
                <button className="fm-add-btn" onClick={addTeammate} disabled={typeof teammateDraftId !== "number"}>
                  +
                </button>
              </div>
            </div>

            <div className="fm-vs">vs</div>

            <div>
              <div className="fm-side-label">
                Side B <span className="fm-side-label-badge">Opponents</span>
              </div>

              {opponentIds.length === 0 ? (
                <p className="fm-empty">No opponents selected yet.</p>
              ) : (
                <div className="fm-chip-list">
                  {opponentIds.map((id) => (
                    <div key={id} className="fm-chip">
                      <span>{nameById.get(id) || `User ${id}`}</span>
                      <button className="fm-chip-remove" onClick={() => removeOpponent(id)}>
                        x
                      </button>
                    </div>
                  ))}
                </div>
              )}

              <div className="fm-select-row">
                <select
                  aria-label="Add opponent"
                  value={opponentDraftId}
                  onChange={(e) => setOpponentDraftId(e.target.value ? Number(e.target.value) : "")}
                >
                  <option value="">Add opponent...</option>
                  {availableOpponents.map((user) => (
                    <option key={user.id} value={user.id}>
                      {formatPersonName(user)}
                    </option>
                  ))}
                </select>
                <button className="fm-add-btn" onClick={addOpponent} disabled={typeof opponentDraftId !== "number"}>
                  +
                </button>
              </div>
            </div>
          </div>

          {!playersAreValid() && <p className="fm-error fm-flow-error">{playersValidationMessage()}</p>}

          <div className="fm-actions">
            <button className="btn-secondary" onClick={prevStep}>Back</button>
            <button className="btn-primary" onClick={nextStep} disabled={!canGoNext()}>Next</button>
          </div>
        </div>
      )}

      {step === 3 && (
        <div className="fm-card">
          <div className="fm-card-title">Match details</div>
          <div className="fm-card-sub">When the match happens and any extra info</div>

          <div className="fm-field">
            <label>Date and time</label>
            <input type="datetime-local" value={playedAt} onChange={(e) => setPlayedAt(e.target.value)} />
            {!detailsAreValid() && playedAt && <p className="fm-error">Choose a future date and time.</p>}
          </div>

          <div className="fm-field">
            <label>Duration</label>
            <select value={durationMinutes} onChange={(e) => setDurationMinutes(Number(e.target.value))}>
              <option value={60}>1 hour</option>
              <option value={90}>1.5 hours</option>
              <option value={120}>2 hours</option>
              <option value={150}>2.5 hours</option>
              <option value={180}>3 hours</option>
            </select>
          </div>

          <div className="fm-field">
            <label>Notes (optional)</label>
            <textarea
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              rows={3}
              placeholder="For example: location, dress code..."
            />
          </div>

          <div className="fm-field">
            <label>Rules (optional)</label>
            <textarea
              value={rulesText}
              onChange={(e) => setRulesText(e.target.value)}
              rows={3}
              placeholder="Specific rules for this match..."
            />
          </div>

          <div className="fm-actions">
            <button className="btn-secondary" onClick={prevStep}>Back</button>
            <button className="btn-primary" onClick={nextStep} disabled={!canGoNext()}>Next</button>
          </div>
        </div>
      )}

      {step === 4 && selectedSport && (
        <div className="fm-card">
          <div className="fm-card-title">Confirm</div>
          <div className="fm-card-sub">Review the details before sending</div>

          <div className="fm-confirm-row"><span className="fm-confirm-key">Sport</span><span>{selectedSport.label}</span></div>
          <div className="fm-confirm-row">
            <span className="fm-confirm-key">Date & time</span>
            <span>{playedAt ? new Date(playedAt).toLocaleString("nl-BE", { dateStyle: "medium", timeStyle: "short" }) : "-"}</span>
          </div>
          <div className="fm-confirm-row"><span className="fm-confirm-key">Duration</span><span>{durationMinutes} minutes</span></div>
          {notes.trim() && <div className="fm-confirm-row"><span className="fm-confirm-key">Notes</span><span>{notes.trim()}</span></div>}
          {rulesText.trim() && <div className="fm-confirm-row"><span className="fm-confirm-key">Rules</span><span>{rulesText.trim()}</span></div>}

          <div className="fm-confirm-sides">
            <div className="fm-confirm-side-box">
              <div className="fm-confirm-side-title">Side A - Your team</div>
              <div className="fm-confirm-player"><span className="fm-confirm-dot" />{meName}</div>
              {teammateIds.map((id) => (
                <div key={id} className="fm-confirm-player"><span className="fm-confirm-dot" />{nameById.get(id) || `User ${id}`}</div>
              ))}
            </div>
            <div className="fm-confirm-side-box">
              <div className="fm-confirm-side-title">Side B - Opponents</div>
              {opponentIds.map((id) => (
                <div key={id} className="fm-confirm-player"><span className="fm-confirm-dot" />{nameById.get(id) || `User ${id}`}</div>
              ))}
            </div>
          </div>

          <div className="fm-actions">
            <button className="btn-secondary" onClick={prevStep} disabled={submitting}>Back</button>
            <button className="btn-primary" onClick={submitInvite} disabled={submitting}>
              {submitting ? "Creating..." : "Create & invite"}
            </button>
          </div>
        </div>
      )}
    </>
  );
}
