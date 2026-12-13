import Init

/- A model of the two-sheet graph used in minimum_cycle_basis.
   An edge is marked iff it belongs to the current support. -/
namespace Lift
variable {V : Type} (edge : V → V → Prop) (mark : V → V → Bool)

def step (a b : V × Bool) : Prop :=
  edge a.1 b.1 ∧ b.2 = (a.2 ^^ mark a.1 b.1)

theorem disjoint (v w : V) : (v, false) ≠ (w, true) := by
  intro h
  exact Bool.false_ne_true (congrArg Prod.snd h)

def valid (v : V) : List V → Prop
  | [] => True
  | w :: ws => edge v w ∧ valid w ws

def parity (v : V) : List V → Bool
  | [] => false
  | w :: ws => mark v w ^^ parity w ws

def finishAt (v : V) : List V → V
  | [] => v
  | w :: ws => finishAt w ws

/-- A lifted walk with a prescribed sequence of projected vertices. -/
def path (a : V × Bool) : List V → V × Bool → Prop
  | [], b => a = b
  | w :: ws, b => ∃ c : Bool, step edge mark a (w, c) ∧ path (w, c) ws b

/-- General invariant, with no restrictions on node labels, length, or marks. -/
theorem characterize (v : V) (s : Bool) (ws : List V) (b : V × Bool) :
    path edge mark (v, s) ws b ↔
      valid edge v ws ∧ (finishAt v ws, s ^^ parity mark v ws) = b := by
  induction ws generalizing v s with
  | nil => simp [path, valid, finishAt, parity]
  | cons w ws ih =>
    simp [path, step, ih, valid, finishAt, parity, and_assoc]

/-- A path to the opposite copy projects to precisely a closed odd walk. -/
theorem odd_iff (v : V) (ws : List V) :
    path edge mark (v, false) ws (v, true) ↔
      valid edge v ws ∧ finishAt v ws = v ∧ parity mark v ws = true := by
  rw [characterize]
  simp

/-- A simple undirected graph cannot cross sheets in one or two steps
    and come back to the original vertex. -/
theorem lower_bound (loopless : ∀ a, ¬edge a a)
    (symm : ∀ a b, mark a b = mark b a) (v : V) (ws : List V)
    (h : path edge mark (v, false) ws (v, true)) : 3 ≤ ws.length := by
  rw [odd_iff] at h
  match ws with
  | [] => simp [parity] at h
  | [x] =>
    have ex : x = v := h.2.1
    subst x
    exact False.elim (loopless v h.1.1)
  | [x, y] =>
    have ey : y = v := h.2.1
    subst y
    have odd := h.2.2
    simp [parity, symm v x] at odd
  | _ :: _ :: _ :: _ => simp

/-- The triangle with only the edge 1--2 marked attains this bound. -/
theorem triangle :
    path (fun a b : Nat => a ≠ b)
      (fun a b => (a == 1 && b == 2) || (a == 2 && b == 1))
      (0, false) [1,2,0] (0,true) := by
  rw [odd_iff]
  simp [valid, finishAt, parity]

end Lift

#print axioms Lift.disjoint
#print axioms Lift.characterize
#print axioms Lift.odd_iff
#print axioms Lift.lower_bound
#print axioms Lift.triangle
