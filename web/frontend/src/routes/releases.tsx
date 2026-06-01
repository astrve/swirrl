import { Button } from '../components/ui/button'
import { Card, CardContent } from '../components/ui/card'

export function ReleasesPage() {
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-lg font-semibold">Release Studio</h1>
        <Button size="sm" disabled>
          + New release
        </Button>
      </div>

      <Card>
        <CardContent>
          <p className="text-sm text-muted">No releases yet — coming soon</p>
        </CardContent>
      </Card>
    </div>
  )
}
