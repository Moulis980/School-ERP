export interface ClassAttendanceSummary {
  school_class: string
  section: string
  total_students: number
  present: number
  absent: number
  leave: number
  late: number
  half_day: number
  attendance_percentage: number
  marked: boolean
}

// Match section percentages. Include unmarked classes in the denominator.
export function dailyStats(summaries: ClassAttendanceSummary[]) {
  const sum = (key: 'total_students'|'present'|'absent'|'leave'|'late'|'half_day') =>
    summaries.reduce((total,row) => total + row[key], 0)
  const total = sum('total_students')
  const attended = sum('present') + sum('late') + sum('half_day') / 2
  return {
    Present:sum('present'), Absent:sum('absent'), Leave:sum('leave'), Late:sum('late'),
    'Half Day':sum('half_day'), Total:total, attendance_percentage:total ? Math.round(10000 * attended / total) / 100 : 0
  }
}
