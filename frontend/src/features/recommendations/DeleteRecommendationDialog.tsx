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
import { useDeleteRecommendation } from './hooks'
import type { Recommendation } from './types'

interface Props {
  recommendation: Recommendation | null
  onOpenChange: (open: boolean) => void
}

export function DeleteRecommendationDialog({
  recommendation,
  onOpenChange,
}: Props) {
  const deleteMutation = useDeleteRecommendation()

  async function handleConfirm() {
    if (!recommendation) return
    await deleteMutation.mutateAsync(recommendation.id)
    onOpenChange(false)
  }

  return (
    <AlertDialog open={Boolean(recommendation)} onOpenChange={onOpenChange}>
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>Delete recommendation?</AlertDialogTitle>
          <AlertDialogDescription>
            This permanently removes{' '}
            <span className="font-medium text-foreground">
              {recommendation?.title}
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
