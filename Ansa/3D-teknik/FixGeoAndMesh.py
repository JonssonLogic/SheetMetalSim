import ansa
from ansa import guitk, constants,base, mesh
from os.path import expanduser


SCRIPT_DIR = expanduser("~") + "\\.BETA\\ANSA\\version_25.1.1\\3D-teknik\\"
BLANK_NAME = "blank"

# The reference for a tool that lies in the blank plane and so cannot say which
# side of the sheet it is on - usually the blankholder. Tools sandwich the
# sheet, so such a tool is taken to sit opposite the die.
#
# The die is the right reference: there is exactly one of it, it never moves,
# and its cavity walls put it clearly off the blank plane. Punches are numbered
# (punch1, punch2, ...), so no single punch name can be relied on any more.
DIE_NAME = "die"

# Two tool meshing strategies are available. Switch by changing TOOLS_MPAR.
#
#   tools_stl.ansa_mpar   STL, graded by chordal deviation across the whole
#                         surface. No feature recognition, so no radius or angle
#                         threshold to tune - every curved face is refined on its
#                         own curvature. Values are ANSA's own, saved from the
#                         GUI. Currently selected.
#
#   tools_fine.ansa_mpar  General mesher, 2 mm flats with 4 element rows across
#                         every fillet under 8 mm radius. Works well, but depends
#                         on fillet recognition: a curved face that is not
#                         recognised gets no refinement.
#
# Do not coarsen the tools to match the blank. A coarser tool represents the
# tool less accurately, and since ADPENE refines the blank against *tooling
# curvature* it would also give less blank refinement - the opposite of helping
# the sheet follow a radius. If the blank cannot follow, raise MAXLVL (and drop
# DT2MS with it) instead.
TOOLS_MPAR = "tools_stl.ansa_mpar"
BLANK_MPAR = "mesh_feature_parameters.ansa_mpar"

# A tool whose furthest face is closer than this to the blank plane is
# treated as coincident with it, and its side cannot be determined from
# geometry. Real setups offset tools by at least a fraction of a mm.
COINCIDENT_TOL = 1.0e-3


# --- solve levels -----------------------------------------------------------
# Three numbers decide how long a run takes and how much of the result can be
# believed, and they pull against each other:
#
#   blank element size   the starting mesh
#   MAXLVL               how many times LS-DYNA may halve it. R16 Vol I: values
#                        of 1, 2, 3, 4, 5 allow 1, 4, 16, 64, 256 shells per
#                        original shell, so 1 is no refinement at all, 2 is one
#                        halving, 3 is two, and so on.
#   DT2MS                the mass scaling floor
#
# Only the first of the three is an ANSA setting. MAXLVL and DT2MS are
# *CONTROL_* fields, and ANSA is configured not to emit those, so this step
# records them on the blank and step 7 writes them into the copy of
# explicit-main.k it puts beside the exported model.
#
# The dialog has no level selector and shows no estimates - both removed
# 2026-12-02 at the user's request, because students were confused by them.
# The three fields are always editable and open on Standard; the Lecture button
# fills in Lecture's values and Reset puts Standard's back. The name a result
# is recorded under is worked out from its values - see _level_name.

# level -> (blank element size, MAXLVL, DT2MS)
LEVELS = {
    # 4 mm base and one refinement level, so 2 mm finest. A quarter of run 15's
    # blank elements at the same cycle count, which is where the speed comes
    # from - an estimated 14 minutes against run 15's measured 25. The saving is
    # not the full 4x because the rigid tool mesh does not shrink with the blank.
    #
    # It still scales mass: at a -1.0E-6 floor everything below 5.37 mm is
    # scaled, and 2 mm elements carry x13.4. That is four times better than run
    # 15's x56.7 but it is not zero, and it cannot be - with adaptivity on, the
    # refined elements are always below the floor. Lecture is explicitly not
    # quantitative, so this is a cost it is allowed to pay.
    #
    # 2 mm cannot resolve the punch's 1-3 mm fillets: the sheet crosses each one
    # in about 1.5 elements, so they form as a crease rather than a radius. Those
    # fillets only initiate contact with the blank, they do not shape it, which
    # is what makes the trade acceptable here and nowhere else.
    "Lecture":  (4.0, 2, "-1.0E-6"),
    # Run 14, the reference configuration.
    "Standard": (2.0, 2, "-2.5E-7"),
}
DEFAULT_LEVEL = "Standard"

# 1 is a real choice - refinement off, so the blank keeps its starting size for
# the whole run - but a bare "1" reads as one level of refinement, which it is
# not. So that entry says what it means. No run has used it.
#
# Deeper levels can be stopped by the deck before MAXLVL stops them.
# explicit-main.k has ADPSIZE = 1.0, and LS-DYNA does not split a shell whose
# shortest edge is under ADPSIZE (R16 Vol I, *CONTROL_ADAPTIVE), so refinement
# ends at elements of roughly 0.5-1 mm whatever MAXLVL allows. A level beyond
# the one that brings the blank to about 1 mm therefore adds little: anything
# above 2 for a 2 mm blank, above 3 for 4 mm, above 4 for 8 mm. Read from the
# manual, not measured - see open-decisions 8.
MAXLVL_CHOICES = ["1", "2", "3", "4", "5"]
MAXLVL_LABELS = ["1 (no refinement)", "2", "3", "4", "5"]
DT2MS_CHOICES = ["-1.0E-6", "-5.0E-7", "-2.5E-7", "-1.0E-7"]

# explicit.ansa_qual rejects shells under 0.35 mm and over 10 mm, and FixQuality
# enforces both on the blank. Stay well inside that.
MIN_BLANK_LENGTH = 1.0
MAX_BLANK_LENGTH = 8.0

# Until 2026-12-02 the dialog also estimated added mass, cycles and runtime
# from these three numbers, and warned past a mass factor of 5. Removed at the
# user's request: students found the estimates and the warning confusing. The
# method and its calibration against runs 14, 15 and 18 - including the
# unexplained factor of two LS-DYNA adds beyond the arithmetic - are in
# open-decisions 7, and the code in the commits before that date.

# How step 7 finds out what was chosen here: user-defined attributes on the
# blank, which live inside the model and so need no file and no save.
#
# THE NAME YOU CREATE AN ATTRIBUTE WITH IS NOT THE KEY YOU SET IT BY.
# SetEntityCardValues wants the attribute's "Full Name", which ANSA forms as
# "User/<group>/<name>" - measured 2026-09-11. The bare name returns
# 'Field not found!'. ANSA's own attributes on this card, User/cad_material and
# User/cad_thickness, follow the same convention.
#
# _attribute_key reads the Full Name back off the attribute rather than
# assembling it, so a change to that convention cannot silently break this.
#
# FORMING_BLANK is carried alongside the two deck fields for two reasons: the
# dialog reopens on what is saved, blank size included, and step 7 puts all
# three numbers into *TITLE.
LEVEL_ATTRIBUTES = ("FORMING_LEVEL", "FORMING_BLANK", "FORMING_MAXLVL",
                    "FORMING_DT2MS")
ATTRIBUTE_GROUP = "Forming setup"


def _attribute_key(name):
    """The key SetEntityCardValues needs for one of our attributes, or None.

    CreateUserDefinedAttribute returns the existing attribute if it is already
    defined, so this is safe to call every time.
    """
    try:
        attr = base.CreateUserDefinedAttribute(
            deck=constants.LSDYNA, element_type="SECTION_SHELL", name=name,
            type="TEXT", default_value="", group_name=ATTRIBUTE_GROUP,
            read_only=False, accepted_values="")
        if attr is None:
            return None
        return base.GetEntityCardValues(constants.LSDYNA, attr,
                                        ("Full Name",)).get("Full Name")
    except Exception as e:
        print("[ERROR] Could not declare attribute '" + name + "': " + repr(e))
        return None


def _length_text(length):
    """A blank size as it is stored and shown: 4.0, 2.25, 3.125 - never 4.000."""
    text = ("%.3f" % length).rstrip("0")
    return text + "0" if text.endswith(".") else text


def _store_level(blank, level, length, maxlvl, dt2ms):
    """Record the level on the blank for step 7 to read back."""
    wanted = {"FORMING_LEVEL": level,
              "FORMING_BLANK": _length_text(length),
              "FORMING_MAXLVL": str(maxlvl),
              "FORMING_DT2MS": dt2ms}

    fields = {}
    for name, value in wanted.items():
        key = _attribute_key(name)
        if not key:
            print("[ERROR] Solve level not recorded - step 7 will fall back to "
                  + DEFAULT_LEVEL + ".")
            return
        fields[key] = value

    # All four in one call, because a single bad field makes ANSA discard the
    # whole set - its docs are explicit about that. REPORT_ALL so a rejection
    # says which field and why instead of failing mutely, which is exactly how
    # the first version of this went wrong.
    try:
        result = base.SetEntityCardValues(constants.LSDYNA, blank, fields,
                                          debug=constants.REPORT_ALL)
    except Exception as e:
        print("[ERROR] Could not store the solve level: " + repr(e))
        return

    code, problems = result if isinstance(result, tuple) else (result, {})
    if code != 0:
        print("[ERROR] Solve level not recorded - step 7 will fall back to "
              + DEFAULT_LEVEL + ".")
        for field, info in (problems or {}).items():
            print("        " + str(field) + ": " + str(info.get("message")))
        return

    print("[OK] Solve level '" + level + "': blank " + _length_text(length)
          + " mm, MAXLVL " + str(maxlvl) + ", DT2MS " + dt2ms)


def _read_level(blank):
    """The attributes as step 2 last wrote them, "" for any never set.

    None if an attribute could not be declared, which leaves nothing to read.
    """
    values = {}
    for name in LEVEL_ATTRIBUTES:
        key = _attribute_key(name)
        if not key:
            return None
        try:
            value = base.GetEntityCardValues(constants.LSDYNA, blank,
                                             (key,)).get(key)
        except Exception:
            value = None
        values[name] = "" if value is None else str(value).strip()
    return values


def _matching_choice(text, choices):
    """The entry in choices numerically equal to text, or None.

    Numeric rather than textual, so a "-1e-06" typed into ANSA's card still
    finds "-1.0E-6".
    """
    try:
        value = float(text)
    except (TypeError, ValueError):
        return None
    for choice in choices:
        if abs(float(choice) - value) <= 1e-9 * abs(value):
            return choice
    return None


def _saved_choice(blank):
    """Where the dialog should start: what step 2 last recorded on this model.

    Returns (length, maxlvl, dt2ms), or None when nothing usable is saved, in
    which case the dialog opens on DEFAULT_LEVEL.

    Only the values are restored, never the name. The name is worked out again
    from whatever the fields hold when OK is pressed, so a model set up as a
    preset that has since been redefined - Lecture may well change after run
    17 - shows the values it was set up with and is recorded as Custom.
    """
    values = _read_level(blank)
    if not values or not values["FORMING_LEVEL"]:
        return None                     # step 2 has never run on this model

    level = values["FORMING_LEVEL"]
    maxlvl = _matching_choice(values["FORMING_MAXLVL"], MAXLVL_CHOICES)
    dt2ms = _matching_choice(values["FORMING_DT2MS"], DT2MS_CHOICES)
    if maxlvl is None or dt2ms is None:
        # Only reachable by editing the attributes in ANSA's card. Step 7 still
        # honours them; the dialog simply has no way to show them.
        print("[ERROR] The saved level (MAXLVL '" + values["FORMING_MAXLVL"]
              + "', DT2MS '" + values["FORMING_DT2MS"] + "') is not one this"
              " dialog offers.")
        print("        Starting from " + DEFAULT_LEVEL
              + " - pressing OK will replace what is saved.")
        return None

    if values["FORMING_BLANK"]:
        try:
            length = float(values["FORMING_BLANK"])
        except ValueError:
            length = None
        if length is None or not MIN_BLANK_LENGTH <= length <= MAX_BLANK_LENGTH:
            print("[ERROR] The saved blank size '" + values["FORMING_BLANK"]
                  + "' is not usable.")
            print("        Starting from " + DEFAULT_LEVEL
                  + " - pressing OK will replace what is saved.")
            return None
    elif level in LEVELS:
        length = LEVELS[level][0]
    else:
        # Set up before the blank size was carried (2026-09-14). The mesh size
        # cannot be recovered from the attributes, so say so rather than show a
        # default as though it had been saved.
        length = LEVELS[DEFAULT_LEVEL][0]
        print("[ERROR] This model's Custom level was saved without its blank"
              " size.")
        print("        The field shows " + _length_text(length) + " mm - set it"
              " to the size you want before pressing OK.")

    return length, int(maxlvl), dt2ms


def _message(text):
    """A message the student cannot miss.

    The console is the only feedback most steps give, and students do not look
    at it - a refusal has to stop them at the dialog they just pressed OK on.
    Always in ADDITION to the console line, never instead of it: the console is
    still the record of what happened.
    """
    try:
        window = guitk.BCMessageWindowCreate(guitk.constants.BCMessageBoxWarning,
                                             text, True)
        guitk.BCMessageWindowExecute(window)
    except Exception:
        pass        # the console line above it still carries the message


def _typed_number(line_edit):
    """Read a number from a dialog field, whichever decimal separator was used.

    BCLineEditGetDouble returns guitk.constants.blank - a sentinel, not a
    number - when the field does not hold a valid double. The class also runs
    on Swedish Windows, where the decimal separator is a comma, so "2,5" can
    reach us as text that float() will not take. Both separators are accepted.

    Returns None when the field holds nothing usable - empty, or in a form ANSA
    will not parse. Callers must handle that: None cannot be compared with the
    size limits.
    """
    try:
        value = guitk.BCLineEditGetDouble(line_edit)
    except Exception:
        value = None

    if value is not None and value != guitk.constants.blank:
        try:
            return float(value)
        except (TypeError, ValueError):
            pass

    try:
        text = guitk.BCLineEditGetText(line_edit).strip()
    except Exception:
        return None
    if not text:
        return None
    try:
        return float(text.replace(",", "."))
    except ValueError:
        return None


def _chosen(data):
    """The blank size, MAXLVL and DT2MS currently in the dialog.

    The length is None when the field holds nothing usable.
    """
    length = _typed_number(data[0])
    # By position, not by text: the first entry reads "1 (no refinement)".
    maxlvl = int(MAXLVL_CHOICES[guitk.BCComboBoxCurrentItem(data[1])])
    dt2ms = guitk.BCComboBoxCurrentText(data[2])
    return length, maxlvl, dt2ms


def _fill(data, length, maxlvl, dt2ms):
    """Put a blank size, MAXLVL and DT2MS into the dialog's three fields."""
    # The typed setter, to match BCLineEditCreateDouble.
    guitk.BCLineEditSetDouble(data[0], length)
    guitk.BCComboBoxSetCurrentItem(data[1], MAXLVL_CHOICES.index(str(maxlvl)))
    guitk.BCComboBoxSetCurrentItem(data[2], DT2MS_CHOICES.index(dt2ms))


def _lecture_pressed(button, data):
    """Fill in Lecture's values. Nothing is locked: any field can still change."""
    _fill(data, *LEVELS["Lecture"])
    return 0


def _reset_pressed(button, data):
    """Put Standard's values back, whatever the dialog opened on."""
    _fill(data, *LEVELS[DEFAULT_LEVEL])
    return 0


def _level_name(length, maxlvl, dt2ms):
    """Standard or Lecture when the values are exactly that level's, else Custom.

    There is nothing to choose a name with any more, so it is worked out from
    the values: pressing Lecture and then changing one field gives Custom, and
    typing Standard's values by hand gives Standard. Step 7 shows the name and
    puts it in *TITLE beside the values themselves.
    """
    for name, (size, levels, scaling) in LEVELS.items():
        if (abs(size - length) <= 1e-9 * size and levels == maxlvl
                and scaling == dt2ms):
            return name
    return "Custom"


def _ok_pressed(w, data):
    length, maxlvl, dt2ms = _chosen(data)
    if length is None:
        print("[ERROR] Blank element size is not a number - type it as 2.0"
              " or 2,0")
        _message("The blank element size is not a number.<br><br>"
                 "Type it as <b>2.0</b> or <b>2,0</b>.")
        return False        # 0 leaves the dialog open
    if not MIN_BLANK_LENGTH <= length <= MAX_BLANK_LENGTH:
        print("[ERROR] Blank element size must be between %.1f and %.1f mm"
              % (MIN_BLANK_LENGTH, MAX_BLANK_LENGTH))
        _message("The blank element size must be between <b>%.1f</b> and"
                 " <b>%.1f</b> mm.<br><br>Outside that, ANSA's own quality"
                 " criteria reject the mesh."
                 % (MIN_BLANK_LENGTH, MAX_BLANK_LENGTH))
        return False        # 0 leaves the dialog open
    _run(_level_name(length, maxlvl, dt2ms), length, maxlvl, dt2ms)
    return True


def _faces_of(pid):
    """All geometry faces belonging to a property."""
    return base.CollectEntities(constants.LSDYNA, pid, "FACE", True)


def _unit(v):
    """Normalise a vector, or None if it has no length."""
    m = (v[0] * v[0] + v[1] * v[1] + v[2] * v[2]) ** 0.5
    if m == 0.0:
        return None
    return (v[0] / m, v[1] / m, v[2] / m)


def _blank_plane(blank):
    """Origin and unit normal of the blank.

    The blank is flat at setup time, and that makes its NORMAL a far better
    reference than its centroid. Tool surfaces frequently sit exactly on the
    blank - the flange of a die, or a blankholder face - and for those the
    centroid-to-centroid vector collapses to noise, which is precisely the
    case where getting the direction right matters most. A plane normal is a
    global direction and does not degrade when surfaces are coincident.
    """
    centres, normals = [], []
    for f in _faces_of(blank):
        c = base.Cog(f)
        n = base.GetFaceOrientation(f)
        if c and n:
            centres.append(c)
            normals.append(n)
    if not centres:
        return None, None
    k = len(centres)
    origin = tuple(sum(c[i] for c in centres) / k for i in range(3))
    normal = _unit(tuple(sum(n[i] for n in normals) / k for i in range(3)))
    return origin, normal


def _furthest_offset(faces, origin, normal):
    """Signed distance from the blank plane of the face furthest off it.

    The extreme, not the mean: a tool's flange region is often coincident with
    the blank while its walls and radii are not, and it is that off-plane
    geometry which reveals which side of the blank the tool sits on. Averaging
    would let a large coincident flange drown out the signal.
    """
    furthest = 0.0
    for f in faces:
        c = base.Cog(f)
        if not c:
            continue
        d = sum(normal[i] * (c[i] - origin[i]) for i in range(3))
        if abs(d) > abs(furthest):
            furthest = d
    return furthest


def _faces_point_along(faces, direction):
    """Majority vote: do these faces' normals point along 'direction'?

    The caller re-orients the part immediately before calling this, so the
    part is uniform and is either right or wrong as a whole - one vote, one
    decision. Voting over every face rather than testing one keeps a die with
    deep side walls from being decided by an unrepresentative facet.
    """
    score = 0
    for f in faces:
        normal = base.GetFaceOrientation(f)
        if not normal:
            continue
        score += 1 if sum(normal[i] * direction[i] for i in range(3)) > 0 else -1
    return score >= 0


def _inconsistent_edges(pid):
    """Shared edges where the two adjacent faces disagree on orientation.

    base.CheckAdjacentFacesOrientation returns True for single (red) and
    triple (blue) cons, so this only counts genuine double-cons mismatches.
    """
    bad = 0
    for c in base.CollectEntities(constants.LSDYNA, pid, "CONS", True):
        try:
            if base.CheckAdjacentFacesOrientation(c) is False:
                bad += 1
        except Exception:
            pass
    return bad


def _shared_between_parts(pids, search_type, faces_of):
    """Edges or corner points that faces of two or more parts have in common.

    search_type is "CONS", with faces_of = base.GetFacesOfCons, or "HOT POINT",
    with base.GetFacesOfHotPoints. Once meshed, a shared CONS is a row of nodes
    the parts share and a shared hot point is a node they share.

    Returns a list of (entity, "blank+die") pairs. Returns None when nothing of
    that type could be collected at all: a model with faces always has CONS and
    hot points, so an empty collection means the question was asked the wrong
    way, not that the answer is "none" - the trap that kept "SHELL" reporting
    no mesh.
    """
    owner = {}
    for pid in pids:
        for f in _faces_of(pid):
            owner[f._id] = pid
    if not owner:
        return []

    entities = base.CollectEntities(constants.LSDYNA, None, search_type)
    if not entities:
        return None

    shared = []
    for e in entities:
        names = {}
        for f in faces_of(e) or []:
            pid = owner.get(f._id)
            if pid is not None:
                names[pid._id] = str(pid._name)
        if len(names) > 1:
            shared.append((e, "+".join(sorted(names.values()))))
    return shared


def _summary(shared):
    """Which parts are joined, and how many times: 'blank+die (3), ...'."""
    counts = {}
    for _, parts in shared:
        counts[parts] = counts.get(parts, 0) + 1
    return ", ".join("%s (%d)" % (p, n) for p, n in sorted(counts.items()))


def _keep_parts_apart(pids):
    """Stitch each part's own faces together, and never two parts together.

    base.Topo() joins CONS and hot points that lie within ANSA's matching
    distance, and by default it does so across parts too - paste_different_pids
    defaults to True. A shared CONS carries ONE row of nodes, and a shared hot
    point one node, for every face on it, so two parts joined by topology share
    nodes there however the meshing is scoped: hiding a part decides which
    faces get meshed, not which nodes a CONS has.

    This CAD makes that easy to hit, because the tools sit on the blank or a
    fraction of a millimetre off it. Measured on Uppgift_2's STEP files
    (2026-12-02): the die's
    flange lies 0.15 mm under the blank, inside the 0.2 mm ctolerance set in
    ANSA.defaults, along a 50 mm straight edge - and after a bare base.Topo()
    the user found the blank's corner at the end of that edge merged with the
    die. A blank node shared with a rigid tool is fastened to it; two rigid
    tools may not share nodes at all (R16 *MAT_RIGID remark 2).

    Within a part the stitching is wanted: it makes the mesh continuous across
    face boundaries, and AutoCalculateOrientation can only carry orientation
    across faces that are connected.

    Topo never takes a join apart, so a model put through step 2 before this
    change keeps its joins unless they are released here. Releasing also parts
    faces of ONE part that met on the same edge or point, which is why the Topo
    below covers every CONS rather than the visible ones a bare Topo() takes.
    """
    joins = (("CONS", base.GetFacesOfCons, base.ReleaseCons, "edges"),
             ("HOT POINT", base.GetFacesOfHotPoints, base.HotPointsRelease,
              "corner points"))

    # Edges first, then the corner points read afresh. Whether releasing an
    # edge also frees the points at its ends is not documented, and a point
    # left shared is a node left shared - which is what the user found.
    # HotPointsRelease frees the edges next to a point as well; the Topo below
    # joins those again within each part.
    for search_type, faces_of, release, what in joins:
        shared = _shared_between_parts(pids, search_type, faces_of)
        if not shared:
            continue
        try:
            released = release([e for e, _ in shared]) == 1
        except Exception as err:
            print("[ERROR] " + repr(err))
            released = False
        print("%s %d %s joining two parts: %s"
              % ("[OK] Released" if released else "[ERROR] Could not release",
                 len(shared), what, _summary(shared)))

    base.Topo(cons="all", paste_different_pids=False)

    # Checked again after the Topo, so that a join from anywhere - a release
    # that failed, or ANSA not honouring the flag - is reported here rather
    # than found in the run.
    clean = True
    for search_type, faces_of, _, what in joins:
        shared = _shared_between_parts(pids, search_type, faces_of)
        if shared is None:
            print("[ERROR] Could not collect the model's " + what
                  + " - not checked whether two parts share any")
            clean = False
        elif shared:
            print("[ERROR] %d %s still join two parts: %s"
                  % (len(shared), what, _summary(shared)))
            print("        Their meshes will share nodes there.")
            clean = False
    if clean:
        print("[OK] Topology: each part connected on its own - no edge or"
              " corner point is shared between parts")


def orient_tools_towards_blank(blank, tools):
    """Aim every tool's shell normals at the blank.

    *CONTACT_FORMING_* is one-way and orientation-sensitive: the tool's
    a tool's normal must point AT the blank, so a tool whose normals face
    away projects its contact surface to the wrong side of itself and the
    tools pass straight through the sheet. (ANSA draws the yellow side
    opposite the normal, so a correctly oriented tool shows GREY to the
    blank.)

    Direction is decided against the blank's PLANE, not its centroid - see
    _blank_plane(). The rule is: a tool above the blank must point down, a
    tool below must point up.

    A tool lying entirely in the blank plane - usually the blankholder - cannot
    be placed by that test, and is taken to sit opposite the die. Its own
    geometry is tried first though: a blankholder with any depth or draw radius
    places itself, and that is what makes a die-side blankholder come out right
    instead of relying on how the press is arranged.

    Runs on the geometry before meshing. Both mesh parameter files set
    orientation_definition = Fix, so the mesh inherits what is set here.
    """
    origin, normal = _blank_plane(blank)
    if not origin or not normal:
        print("[ERROR] Blank has no usable geometry - cannot orient tool normals")
        return

    # --- pass 1: make each tool uniform, and measure which side it is on ---
    measured = []
    for tool in tools:
        if not _faces_of(tool):
            print("[ERROR] No geometry found for '" + tool._name + "'")
            continue

        # Make this part internally consistent HERE, not earlier. The
        # AutoCalculateOrientation up in FixGeoMesh runs before
        # CheckAndFixGeometry, which rebuilds triple cons and needle faces and
        # can leave individual faces inverted again. Flipping a whole part
        # preserves whatever inconsistency it inherits, so the part has to be
        # made uniform immediately before the vote.
        base.Or(tool)                     # InvertGeomOrientation is visible-only
        base.AutoCalculateOrientation([tool], True)

        bad = _inconsistent_edges(tool)
        if bad:
            print("[ERROR] '" + tool._name + "' still has " + str(bad)
                  + " inconsistently oriented face edges after re-orienting.")
            print("        Its macros are probably not all connected. Fix the")
            print("        geometry, or invert the odd faces by hand in ANSA.")

        # Re-collect: CheckAndFixGeometry and the re-orient may have changed them.
        faces = _faces_of(tool)
        measured.append((tool, faces, _furthest_offset(faces, origin, normal)))

    # Which side of the blank plane the die is on, for tools that lie in it.
    die_offset = 0.0
    for tool, _, offset in measured:
        if str(tool._name) == DIE_NAME:
            die_offset = offset
            break

    # Fallback when there is no die, or the die lies in the blank plane itself:
    # the most clearly offset tool, whichever it is.
    reference = 0.0
    for _, _, offset in measured:
        if abs(offset) > abs(reference):
            reference = offset

    # --- pass 2: decide direction and flip ---
    for tool, faces, offset in measured:
        if abs(offset) >= COINCIDENT_TOL:
            # Its own geometry says which side it is on. Tried first for every
            # tool, the blankholder included: a blankholder with any depth or
            # draw radius places itself, and measured geometry beats any
            # assumption about how the press is arranged.
            above = offset > 0
            note = "sits %s the blank (%.2f mm)" % (
                "above" if above else "below", offset)
        elif abs(die_offset) >= COINCIDENT_TOL:
            # Every face lies in the blank plane, so its own geometry cannot
            # say which side it is on. Tools sandwich the sheet, so assume it
            # sits opposite the die.
            above = die_offset < 0
            note = ("lies in the blank plane, inferred %s it (opposite the %s)"
                    % ("above" if above else "below", DIE_NAME))
        elif abs(reference) >= COINCIDENT_TOL:
            above = reference < 0
            note = ("lies in the blank plane and there is no %s, inferred %s it"
                    " (opposite the other tools)"
                    % (DIE_NAME, "above" if above else "below"))
        else:
            print("[ERROR] '" + tool._name + "' lies in the blank plane and no"
                  " other tool is offset either -")
            print("        cannot tell which side it is on. Orient it by hand:"
                  " its normals must point at the blank.")
            continue

        # On the +normal side it must point back along -normal, and vice versa.
        sense = -1.0 if above else 1.0
        direction = tuple(sense * normal[i] for i in range(3))

        base.Or(tool)
        if _faces_point_along(faces, direction):
            print("[OK] '" + tool._name + "' " + note + ", normals already correct")
        else:
            base.InvertGeomOrientation()
            print("[OK] '" + tool._name + "' " + note + ", flipped normals")


def _enable_feature_treatment():
    """Turn on Feature Manager treatment application.

    ANSA.defaults ships with:

        always_ask_apply_treatment = true
        apply_treatmment           = false      (ANSA's own spelling)

    Recognition and treatment are separate. base.FeatureHandler().recognize()
    identifies the fillets - that part demonstrably works - but with
    apply_treatmment off the treatment defined in treatment_fillet is never
    applied, so rows_number has no effect and the fillets fall back to whatever
    the general curvature criterion produces (measured: 0.75 mm at a 2 mm
    target, i.e. 2-3 elements across a small fillet).

    Set at runtime rather than in ANSA.defaults because ANSA rewrites that file
    when it exits, which would silently undo it.
    """
    for key, value in (("apply_treatmment", "true"),
                       ("always_ask_apply_treatment", "false")):
        try:
            base.SetANSAdefaultsValues({key: value})
            back = base.GetANSAdefaultsValues((key,)).get(key)
            print("[OK] " + key + " = " + str(back))
        except Exception as e:
            print("[ERROR] could not set " + key + ": " + repr(e))


def _report_tool_mesh(tools):
    """Confirm the tools actually got a mesh.

    Worth checking explicitly: an earlier version of this pass used ANSA's STL
    mesher, which returned success and silently produced nothing at all. The
    tools looked fine in the model tree and were simply unmeshed.
    """
    for tool in tools:
        # "ELEMENT_SHELL", not "SHELL": in the LS-DYNA deck the generic name
        # collects nothing at all. Measured 2026-09-16 - it returned 0 for every
        # part including the meshed blank, so this check had been reporting NO
        # mesh on perfectly meshed tools for as long as it has existed.
        n = len(base.CollectEntities(constants.LSDYNA, tool, "ELEMENT_SHELL", True))
        if n == 0:
            print("[ERROR] '" + tool._name + "' got NO mesh. Check that "
                  + TOOLS_MPAR + " is installed.")
        else:
            print("[OK] '" + tool._name + "' meshed: " + str(n) + " elements")


def FixGeoMesh():
    """Ask for the blank size, MAXLVL and DT2MS, then fix, mesh and check.

    The parts are checked before the dialog opens, so a student who has not run
    step 1 is told that rather than being asked questions about a model that
    does not exist yet.
    """
    pids = base.CollectEntities(constants.LSDYNA, None, "SECTION_SHELL", False)
    if not pids:
        print("[ERROR] No parts, import geometry!")
        return
    if not any(p._name == BLANK_NAME for p in pids):
        print("[ERROR] No part named '" + BLANK_NAME
              + "' - run '1. Open parts' first")
        return

    TopWindow = guitk.BCWindowCreate("Fix, mesh and check",
                                     guitk.constants.BCOnExitDestroy)
    group = guitk.BCButtonGroupCreate(TopWindow, "Solve level",
                                      guitk.constants.BCVertical)

    # The range is in the label because nothing checks the field while it is
    # typed in any more - only OK does, and it refuses with a dialog.
    guitk.BCLabelCreate(group, "Blank element size [mm], %g to %g:"
                        % (MIN_BLANK_LENGTH, MAX_BLANK_LENGTH))
    length_edit = guitk.BCLineEditCreateDouble(group, LEVELS[DEFAULT_LEVEL][0])
    guitk.BCLabelCreate(group, "Adaptive levels (MAXLVL):")
    maxlvl_box = guitk.BCComboBoxCreate(group, MAXLVL_LABELS)
    guitk.BCLabelCreate(group, "Mass scaling floor (DT2MS):")
    dt2ms_box = guitk.BCComboBoxCreate(group, DT2MS_CHOICES)

    data = [length_edit, maxlvl_box, dt2ms_box]

    # The buttons only fill in the fields. Nothing is locked, and what the
    # fields hold when OK is pressed is what is used.
    presets = guitk.BCBoxLayoutCreate(group, guitk.constants.BCHorizontal)
    guitk.BCPushButtonCreate(presets, "Lecture", _lecture_pressed, data)
    guitk.BCPushButtonCreate(presets, "Reset", _reset_pressed, data)

    guitk.BCSpacerCreate(group)
    guitk.BCSpacerCreate(TopWindow)
    guitk.BCDialogButtonBoxCreate(TopWindow)

    # Start from what this model already has, so opening step 2 again does not
    # quietly put a model back to Standard. Reset is there for that.
    blank = next(p for p in pids if p._name == BLANK_NAME)
    saved = _saved_choice(blank)
    if saved:
        _fill(data, *saved)
        length, maxlvl, dt2ms = saved
        print("[OK] Starting from the values saved on this model: blank "
              + _length_text(length) + " mm, MAXLVL " + str(maxlvl)
              + ", DT2MS " + dt2ms)
    else:
        _fill(data, *LEVELS[DEFAULT_LEVEL])

    guitk.BCWindowSetAcceptFunction(TopWindow, _ok_pressed, data)

    guitk.BCShow(TopWindow)


def _run(level, length, maxlvl, dt2ms):

    pids = base.CollectEntities(constants.LSDYNA, None, "SECTION_SHELL", False) 				# Select all pids

    if not pids:
        print("[ERROR] No parts, import geometry!")
        return

    blank = next((p for p in pids if p._name == BLANK_NAME), None)
    if not blank:
        print("[ERROR] No part named 'blank' - run '1. Open parts' first")
        return
    tools = [p for p in pids if p._name != BLANK_NAME]

    # Before meshing, so that a failure here is reported next to the mesh it
    # belongs with rather than half an hour later at export.
    _store_level(blank, level, length, maxlvl, dt2ms)

    # Was a bare base.Topo(), which joined the blank to any tool whose edge lay
    # within 0.2 mm of it - see _keep_parts_apart. Before AutoCalculateOrientation,
    # which can only carry orientation across faces that are connected.
    _keep_parts_apart(pids)

    base.AutoCalculateOrientation(pids, True) 													# Orient pids
    ret = base.CheckAndFixGeometry(pids, ["TRIPLE CONS", "NEEDLE FACE"], [1, 1], True, True)	# Geometry check and fix ([1,1] for two errors etc.)
    # CheckAndFixGeometry returns None when nothing is wrong, and a dict of what
    # failed when something is - so None is the GOOD outcome. This read the
    # other way round until 2026-09-16: it printed [ERROR] on clean geometry,
    # and [OK] on geometry with faults in it.
    if ret is None:
        print("[OK] Geometry")
    else:
        remaining = ret.get("remaining_errors") if isinstance(ret, dict) else None
        if remaining:
            print("[ERROR] Geometry: " + ", ".join(str(e) for e in remaining))
        else:
            print("[OK] Geometry - faults found and fixed")

    # base.Or() hides everything else, so restore the view whatever happens.
    try:
        # Aim the tools at the blank last, so nothing above can undo it.
        orient_tools_towards_blank(blank, tools)

        # Tools first. They are rigid, so element quality and time step are
        # irrelevant - only how faithfully the mesh follows the real radii
        # matters, and rigid bodies cost nothing in the LS-DYNA time step.
        #
        # Reconstruct and FixQuality are deliberately NOT run on the tools:
        # they move nodes to satisfy quality criteria, which is exactly what
        # pulls the mesh off the radii. (v2025 did run them here, because with
        # everything visible at once they could not be scoped to the blank.)
        if tools:
            base.Or(tools)
            mesh.ReadMeshParams(SCRIPT_DIR + TOOLS_MPAR)
            _enable_feature_treatment()
            # Feature recognition on the tools too. The General mesher only
            # applies fillet treatment to features that have been recognised,
            # and fillet treatment is how it resolves a tool radius.
            base.FeatureHandler(tools).recognize()
            tool_faces = []
            for tool in tools:
                tool_faces.extend(_faces_of(tool))
            mesh.Mesh(tool_faces)
            _report_tool_mesh(tools)

        # Then the blank, which does need quads - for the ELFORM 16 shells and
        # for the ADPOPT=1 adaptive remeshing. mesh.Reconstruct and
        # mesh.FixQuality act on whatever is visible, so isolating the blank
        # here is what keeps them off the tool mesh.
        base.Or(blank)
        mesh.ReadMeshParams(SCRIPT_DIR + BLANK_MPAR)
        # After ReadMeshParams, which would otherwise put target_element_length
        # straight back to the file's own value. Set through the API rather than
        # by editing the .ansa_mpar: hand-written values in those files have
        # silently dropped everything after the edited line before now.
        if mesh.SetMeshParamTargetLength("absolute", length) == 1:
            print("[OK] Blank element size " + ("%.1f" % length) + " mm")
        else:
            print("[ERROR] Could not set the blank element size - the mesh will"
                  " use " + BLANK_MPAR + "'s own value")
        # Feature recognition
        fh = base.FeatureHandler([blank])
        fh.recognize()

        # Read the criteria before meshing, not after - otherwise the first
        # pass runs on whatever happened to be loaded in the session.
        mesh.ReadQualityCriteria(SCRIPT_DIR + "explicit.ansa_qual")
        # Generate mesh
        blank_faces = _faces_of(blank)
        if blank_faces:
            mesh.Mesh(blank_faces)
            mesh.Reconstruct()
            mesh.FixQuality()
            print("[OK] Mesh on blank")
        else:
            print("[ERROR] Blank has no geometry to mesh")
    finally:
        base.All()

    # Intersection and penetration check
    # None means none were found, a list means they were - so None is the GOOD
    # outcome here too. Until 2026-09-16 this printed [ERROR] for the all-clear
    # and, worse, [OK] when it found real intersections.
    #
    # Measured on s_rail 2026-09-16, the first time this check really ran: a
    # correctly set up model reports NONE. Tools coincident with the blank - the
    # thickness offset is made by MST in the contact, not in the geometry - do
    # not register as intersections. So a non-zero count here is worth looking
    # at, not something this CAD produces by design.
    ret_val = base.CheckIntersections(True, False, False)
    if ret_val is None:
        print("[OK] No intersections or penetrations")
    else:
        found = len(ret_val) if isinstance(ret_val, list) else ret_val
        print("[ERROR] Intersections or penetrations found: " + str(found))
        print("        Look at them before exporting - a tool crossing the")
        print("        sheet will not form correctly.")


if __name__ == '__main__':
    FixGeoMesh()
