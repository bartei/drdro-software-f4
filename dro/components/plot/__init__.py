def position_mm(axis):
    """Plot geometry and tolerance are held in mm. Linear axes report display units."""
    return axis.scaledPosition / float(axis.formats.factor)
