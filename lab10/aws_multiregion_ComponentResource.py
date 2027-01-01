import pulumi
import pulumi_aws as aws


class RegionalBucket(pulumi.ComponentResource):
    def __init__(self, name: str, region: str, bucket_name_prefix: str,
                 lifecycle_days: int = 90, opts=None):
        super().__init__("lab:index:RegionalBucket", name, {}, opts)

        provider = aws.Provider(f"{name}-provider",
            region=region,
            opts=pulumi.ResourceOptions(parent=self)
        )

        resource_opts = pulumi.ResourceOptions(parent=self, provider=provider)

        self.bucket = aws.s3.Bucket(f"{bucket_name_prefix}-{name}-bucket",
            tags={"Region": region},
            opts=resource_opts
        )

        aws.s3.BucketVersioning(f"{name}-versioning",
            bucket=self.bucket.id,
            versioning_configuration=aws.s3.BucketVersioningVersioningConfigurationArgs(
                status="Enabled"
            ),
            opts=resource_opts
        )

        aws.s3.BucketLifecycleConfiguration(f"{name}-lifecycle",
            bucket=self.bucket.id,
            rules=[aws.s3.BucketLifecycleConfigurationRuleArgs(
                id="glacier-transition",
                status="Enabled",
                filter=aws.s3.BucketLifecycleConfigurationRuleFilterArgs(prefix=""),
                transitions=[aws.s3.BucketLifecycleConfigurationRuleTransitionArgs(
                    days=lifecycle_days,
                    storage_class="GLACIER"
                )]
            )],
            opts=resource_opts
        )

        self.register_outputs({
            "bucket_id": self.bucket.id,
            "bucket_arn": self.bucket.arn
        })


lifecycle_days_by_region = {
    "us-east-1": 30,
    "us-west-2": 60,
}

buckets = {
    region: RegionalBucket(f"lab-{region}",
        region=region,
        bucket_name_prefix="mlops",
        lifecycle_days=days
    )
    for region, days in lifecycle_days_by_region.items()
}

pulumi.export("bucket_arns", {r: b.bucket.arn for r, b in buckets.items()})
