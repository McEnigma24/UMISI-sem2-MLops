import pulumi
import pulumi_aws as aws

regions = ["us-east-1", "us-west-2"]  # us-east-2 blokuje AWS Academy (403 na CreateBucket)
buckets = {}

for region in regions:
    # Osobny provider = połączenie z danym regionem
    provider = aws.Provider(f"provider-{region}", region=region)
    opts = pulumi.ResourceOptions(provider=provider)

    bucket = aws.s3.Bucket(f"bucket-{region}",
        tags={"Region": region},
        opts=opts
    )

    # Przechowuje stare wersje plików
    aws.s3.BucketVersioning(f"versioning-{region}",
        bucket=bucket.id,
        versioning_configuration=aws.s3.BucketVersioningVersioningConfigurationArgs(
            status="Enabled"
        ),
        opts=opts
    )

    # Po 90 dniach przenosi pliki do tańszego archiwum
    aws.s3.BucketLifecycleConfiguration(f"lifecycle-{region}",
        bucket=bucket.id,
        rules=[aws.s3.BucketLifecycleConfigurationRuleArgs(
            id="glacier-transition",
            status="Enabled",
            filter=aws.s3.BucketLifecycleConfigurationRuleFilterArgs(prefix=""),
            transitions=[aws.s3.BucketLifecycleConfigurationRuleTransitionArgs(
                days=90,
                storage_class="GLACIER"
            )]
        )],
        opts=opts
    )

    buckets[region] = bucket

pulumi.export("bucket_arns", {r: b.arn for r, b in buckets.items()})