import argparse
import warnings

from backend.app.domain.training.pipeline import TrainConfig
from backend.app.services.training_service import TrainingService

warnings.filterwarnings("ignore", message=".*pkg_resources.*")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project_root", type=str, default=".", help="项目根目录")
    parser.add_argument("--dataset1_excel", type=str, default="dataset3.xlsx")
    parser.add_argument("--dataset1_sheet", type=str, default="online_shopping_10_cats")
    parser.add_argument("--dataset2_excel", type=str, default="dataset2.xlsx")
    parser.add_argument("--dataset4_excel", type=str, default="data/dataset4/dataset4.xlsx")
    parser.add_argument("--dataset4_sheet", type=str, default=None)
    parser.add_argument("--posneg_dir", type=str, default="jd_4000")
    parser.add_argument("--base_model", type=str, default="hfl/chinese-roberta-wwm-ext")
    parser.add_argument("--max_length", type=int, default=128)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--do_mlm", action="store_true")
    parser.add_argument("--mlm_epochs", type=int, default=1)
    parser.add_argument("--mlm_batch_size", type=int, default=32)
    parser.add_argument("--clf_epochs", type=int, default=3)
    parser.add_argument("--clf_batch_size", type=int, default=16)
    parser.add_argument("--lr", type=float, default=2e-5)
    parser.add_argument("--stopwords_path", type=str, default=None)
    args = parser.parse_args()

    cfg = TrainConfig(
        base_model=args.base_model,
        max_length=args.max_length,
        seed=args.seed,
        do_mlm=args.do_mlm,
        mlm_epochs=args.mlm_epochs,
        mlm_batch_size=args.mlm_batch_size,
        clf_epochs=args.clf_epochs,
        clf_batch_size=args.clf_batch_size,
        lr=args.lr,
        dataset1_excel=args.dataset1_excel,
        dataset1_sheet=args.dataset1_sheet,
        dataset2_excel=args.dataset2_excel,
        dataset4_excel=args.dataset4_excel,
        dataset4_sheet=args.dataset4_sheet,
        posneg_dir=args.posneg_dir,
        stopwords_path=args.stopwords_path,
    )
    result = TrainingService().run(project_root=args.project_root, cfg=cfg)
    print("=== DONE ===")
    print("model_dir:", result["model_dir"])
    print("test_metrics:", result["test_metrics"])
    print("run_result.json 已保存到项目根目录。")


if __name__ == "__main__":
    main()
