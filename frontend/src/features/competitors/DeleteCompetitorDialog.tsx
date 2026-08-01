import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from '@/components/ui/alert-dialog'
import { useDeleteCompetitor } from './hooks'
import type { Competitor } from './types'

interface Props {
  competitor: Competitor | null
  onOpenChange: (open: boolean) => void
}

export function DeleteCompetitorDialog({ competitor, onOpenChange }: Props) {
  const deleteMutation = useDeleteCompetitor()

  async function handleConfirm() {
    if (!competitor) return
    await deleteMutation.mutateAsync(competitor.id)
    onOpenChange(false)
  }

  return (
    <AlertDialog open={Boolean(competitor)} onOpenChange={onOpenChange}>
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>Delete competitor?</AlertDialogTitle>
          <AlertDialogDescription>
            This permanently removes{' '}
            <span className="font-medium text-foreground">
              {competitor?.company_name}
            </span>
            . This action cannot be undone.
          </AlertDialogDescription>
        </AlertDialogHeader>
        <AlertDialogFooter>
          <AlertDialogCancel>Cancel</AlertDialogCancel>
          <AlertDialogAction
            onClick={handleConfirm}
            disabled={deleteMutation.isPending}
          >
            {deleteMutation.isPending ? 'Deleting…' : 'Delete'}
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  )
}
